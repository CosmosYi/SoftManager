# User Story Gap Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the non-A2 user story gaps from Review1: S2 search filters, A4/A6 admin reservation management, A7 sign-in statistics, and M2 runtime system parameters.

**Architecture:** Keep the existing FastAPI route -> service -> repository flow and the existing Vue module/view split. Add small methods to the services that already own each behavior, then expose them through current API clients and admin/student pages.

**Tech Stack:** FastAPI, Pydantic, SQLAlchemy/in-memory repositories, pytest, Vue 3, TypeScript, Element Plus, vue-tsc/Vite.

---

## File Map

- `backend/app/modules/reservation/service.py`: add campus/room filtering and parameter-driven max duration.
- `backend/app/modules/admin/service.py`: add reservation listing, admin create, admin cancel, and system parameter parsing helpers.
- `backend/app/modules/signin/service.py`: read active auto-cancel/sign-in timing parameters.
- `backend/app/modules/notification/service.py`: read active reminder timing parameters.
- `backend/app/infrastructure/persistence/inmemory.py`: add `list_reservations` to match SQLAlchemy repository behavior.
- `backend/app/api/schemas.py`: add admin reservation request/response schemas and optional stat fields.
- `backend/app/api/routes/reservation.py`: accept search `campus` and `room_id` query params.
- `backend/app/api/routes/admin.py`: add admin reservation list/create/cancel endpoints.
- `backend/app/api/routes/system.py`: add sign-in rate to dashboard stats.
- `backend/tests/test_reservation_service.py`: extend tracked service tests for S2 and M2.
- `backend/tests/test_signin_service.py`: extend tracked service tests for M2 sign-in grace.
- `backend/tests/test_notification_service.py`: extend tracked service tests for M2 reminders.
- `backend/tests/test_api.py`: extend tracked API tests for S2, A4/A6, and A7.
- `frontend/src/api/reservations.ts`: pass campus/room filters and expose `signInRate`.
- `frontend/src/api/admin.ts`: add admin reservation methods.
- `frontend/src/types/api.ts`: add admin reservation payload types and stats `signInRate`.
- `frontend/src/views/student/StudentSeatsView.vue`: add campus and room filters.
- `frontend/src/views/admin/AdminReservationsView.vue`: create admin reservation management view.
- `frontend/src/modules/admin/pages/AdminReservationsPage.vue`: route wrapper for the admin view.
- `frontend/src/views/admin/AdminStatsView.vue`: create admin stats view.
- `frontend/src/modules/admin/pages/AdminStatsPage.vue`: route wrapper for stats.
- `frontend/src/components/stats/StatsDashboard.vue`: display sign-in rate.
- `frontend/src/app/router/index.ts`: add admin reservation and stats routes.
- `frontend/src/app/navigation/index.ts`: add admin navigation items.

## Task 1: S2 Backend Search Filters

**Files:**
- Modify: `backend/tests/test_reservation_service.py`
- Modify: `backend/tests/test_api.py`
- Modify: `backend/app/modules/reservation/service.py`
- Modify: `backend/app/api/routes/reservation.py`

- [ ] **Step 1: Write failing service test**

Add this test to `backend/tests/test_reservation_service.py`:

```python
def test_search_available_seats_filters_by_campus_and_room() -> None:
    service = make_service()

    seats = service.search_available_seats(
        student_id=1,
        start_at=datetime(2026, 5, 1, 18, 0),
        end_at=datetime(2026, 5, 1, 20, 0),
        campus="主校区",
        room_id=20,
    )

    assert [seat.seat_no for seat in seats] == ["S-01"]
```

- [ ] **Step 2: Write failing API test**

Add this test to `backend/tests/test_api.py`:

```python
def test_search_seats_api_filters_by_campus_and_room() -> None:
    client = make_client()
    token = login(client, "student001", "pass123")

    response = client.get(
        "/api/seats/search",
        params={
            "date": "2026-05-01",
            "start_time": "18:00",
            "end_time": "20:00",
            "campus": "主校区",
            "room_id": 20,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [item["seatNo"] for item in response.json()["data"]] == ["S-01"]
```

- [ ] **Step 3: Verify RED**

Run:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_reservation_service.py::test_search_available_seats_filters_by_campus_and_room backend\tests\test_api.py::test_search_seats_api_filters_by_campus_and_room -q
```

Expected: both fail because the service and route do not accept `campus` or `room_id`.

- [ ] **Step 4: Implement search filters**

Change the `search_available_seats` signature in `backend/app/modules/reservation/service.py`:

```python
def search_available_seats(
    self,
    student_id: int,
    start_at: datetime,
    end_at: datetime,
    near_power: bool | None = None,
    near_window: bool | None = None,
    campus: str | None = None,
    room_id: int | None = None,
) -> list[Seat]:
```

Inside the seat loop, after `room = rooms.get(seat.room_id)` and the enabled-room check:

```python
if campus and room.campus != campus:
    continue
if room_id is not None and room.id != room_id:
    continue
```

Change `backend/app/api/routes/reservation.py` to accept the query values and pass them through:

```python
campus: str | None = Query(default=None, description="校区"),
room_id: int | None = Query(default=None, description="自习室 ID"),
```

```python
seats = context.reservation_service.search_available_seats(
    student_id,
    start_at,
    end_at,
    near_power,
    near_window,
    campus=campus,
    room_id=room_id,
)
```

- [ ] **Step 5: Verify GREEN**

Run the same pytest command from Step 3. Expected: pass.

- [ ] **Step 6: Commit**

```powershell
git add -- backend/tests/test_reservation_service.py backend/tests/test_api.py backend/app/modules/reservation/service.py backend/app/api/routes/reservation.py
git commit -m "feat: add room filters to seat search"
```

## Task 2: S2 Frontend Search Filters

**Files:**
- Modify: `frontend/src/api/reservations.ts`
- Modify: `frontend/src/views/student/StudentSeatsView.vue`
- Modify: `frontend/src/types/api.ts` if a reusable search payload type is introduced

- [ ] **Step 1: Write local ignored API test**

Create an ignored local test at `frontend/src/api/reservations.test.ts` that asserts `campus` and `room_id` are sent in the query. This file is ignored by policy and is for local red/green only.

```ts
import { describe, expect, it, vi } from 'vitest'

const requestMock = vi.hoisted(() => vi.fn())

vi.mock('./http', () => ({
  request: requestMock,
}))

const { reservationApi } = await import('./reservations')

describe('reservationApi.searchSeats', () => {
  it('passes campus and room filters to the search endpoint', () => {
    reservationApi.searchSeats('token', '2026-05-01', '18:00', '20:00', false, false, '主校区', 20)

    expect(requestMock).toHaveBeenCalledWith('/api/seats/search', {
      token: 'token',
      query: {
        date: '2026-05-01',
        start_time: '18:00:00',
        end_time: '20:00:00',
        near_power: undefined,
        near_window: undefined,
        campus: '主校区',
        room_id: 20,
      },
    })
  })
})
```

- [ ] **Step 2: Verify RED when a local test is used**

Run:

```powershell
cd frontend; npm test -- src/api/reservations.test.ts
```

Expected: fail before the client accepts or forwards the new filter values.

- [ ] **Step 3: Implement frontend filters**

Update `reservationApi.searchSeats`:

```ts
searchSeats: (
  token: string,
  date: string,
  startTime: string,
  endTime: string,
  nearPower: boolean,
  nearWindow: boolean,
  campus?: string,
  roomId?: number,
) => {
  const normalizeTime = (time: string) => time.length === 5 ? `${time}:00` : time
  return request<SeatSearchItem[]>('/api/seats/search', {
    token,
    query: {
      date,
      start_time: normalizeTime(startTime),
      end_time: normalizeTime(endTime),
      near_power: nearPower || undefined,
      near_window: nearWindow || undefined,
      campus,
      room_id: roomId,
    },
  })
}
```

Update `StudentSeatsView.vue` filters:

```ts
const rooms = ref<RoomItem[]>([])
const filters = ref({
  date: '2026-05-01',
  startTime: '18:00',
  endTime: '20:00',
  campus: '',
  roomId: undefined as number | undefined,
  nearPower: false,
  nearWindow: false,
})
const campusOptions = computed(() => [...new Set(rooms.value.map((room) => room.campus))])
const roomOptions = computed(() => rooms.value.filter((room) => !filters.value.campus || room.campus === filters.value.campus))
```

Load rooms on mount with `api.listRooms(auth.token)` and pass `filters.value.campus` plus `filters.value.roomId` into `api.searchSeats`.

Add two selects to the form:

```vue
<el-select v-model="filters.campus" placeholder="校区" clearable>
  <el-option v-for="campus in campusOptions" :key="campus" :label="campus" :value="campus" />
</el-select>
<el-select v-model="filters.roomId" placeholder="自习室" clearable>
  <el-option v-for="room in roomOptions" :key="room.id" :label="room.name" :value="room.id" />
</el-select>
```

- [ ] **Step 4: Verify frontend**

Run:

```powershell
cd frontend; npm run build
```

Expected: `vue-tsc -b && vite build` succeeds.

- [ ] **Step 5: Commit**

```powershell
git add -- frontend/src/api/reservations.ts frontend/src/views/student/StudentSeatsView.vue frontend/src/types/api.ts
git commit -m "feat: add student room filters"
```

## Task 3: A4/A6 Backend Admin Reservation Management

**Files:**
- Modify: `backend/tests/test_api.py`
- Modify: `backend/app/api/schemas.py`
- Modify: `backend/app/modules/admin/service.py`
- Modify: `backend/app/infrastructure/persistence/inmemory.py`
- Modify: `backend/app/api/routes/admin.py`

- [ ] **Step 1: Write failing API tests**

Add these tests to `backend/tests/test_api.py`:

```python
def test_admin_can_list_reservations_with_sign_in_status() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")

    client.post(
        "/api/reservations",
        json={"seatId": 101, "date": "2026-05-01", "startTime": "18:00", "endTime": "20:00"},
        headers={"Authorization": f"Bearer {student_token}"},
    )

    response = client.get("/api/admin/reservations", headers={"Authorization": f"Bearer {admin_token}"})

    assert response.status_code == 200
    row = response.json()["data"][0]
    assert row["studentId"] == 1
    assert row["studentName"] == "学生甲"
    assert row["status"] == "PENDING_SIGN_IN"
```

```python
def test_admin_can_create_and_cancel_reservation_for_student() -> None:
    client = make_client()
    admin_token = login(client, "admin001", "admin123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    created = client.post(
        "/api/admin/reservations",
        json={"studentId": 2, "seatId": 102, "date": "2026-05-01", "startTime": "18:00", "endTime": "20:00"},
        headers=headers,
    )

    assert created.status_code == 200
    reservation_id = created.json()["data"]["reservationId"]
    assert created.json()["data"]["studentId"] == 2

    cancelled = client.post(f"/api/admin/reservations/{reservation_id}/cancel", headers=headers)

    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["status"] == "CANCELLED_BY_ADMIN"
```

- [ ] **Step 2: Verify RED**

Run:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_api.py::test_admin_can_list_reservations_with_sign_in_status backend\tests\test_api.py::test_admin_can_create_and_cancel_reservation_for_student -q
```

Expected: fail because `/api/admin/reservations` is not registered and in-memory repository lacks `list_reservations`.

- [ ] **Step 3: Add schemas**

In `backend/app/api/schemas.py`, add:

```python
class AdminReservationItem(ReservationItem):
    studentName: str
    username: str


class AdminCancelReservationRequest(BaseModel):
    reason: str | None = None
```

Reuse `CreateReservationRequest` for admin creation because it already includes optional `studentId`.

- [ ] **Step 4: Add repository parity**

In `backend/app/infrastructure/persistence/inmemory.py`, add:

```python
def list_reservations(self) -> list[Reservation]:
    return sorted(self.data.reservations.values(), key=lambda item: item.start_at, reverse=True)
```

- [ ] **Step 5: Add admin service methods**

In `backend/app/modules/admin/service.py`, add methods:

```python
def list_reservations(self) -> list:
    return self.repo.list_reservations()

def create_reservation_for_student(self, reservation_service, student_id: int, seat_id: int, start_at, end_at):
    return reservation_service.create_reservation(student_id, seat_id, start_at, end_at)

def cancel_reservation_for_student(self, reservation_id: int):
    reservation = self.repo.get_reservation(reservation_id)
    if reservation is None:
        raise ReservationError("预约不存在", 404)
    if reservation.status not in ("PENDING_SIGN_IN", "SIGNED_IN"):
        raise ReservationError("当前预约状态不可取消", 400)
    cancelled = self.repo.cancel_reservation(reservation_id, "CANCELLED_BY_ADMIN")
    if cancelled is None:
        raise ReservationError("预约不存在", 404)
    return cancelled
```

- [ ] **Step 6: Add admin routes**

In `backend/app/api/routes/admin.py`, import `AdminReservationItem` and add route helpers to format reservations with user/seat/room context. Add:

```python
@app.get("/api/admin/reservations", response_model=ApiResponse)
def admin_reservations(authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
    context.require_permission(authorization, "reservation:view")
    return ApiResponse(data=[to_admin_reservation_item(item).model_dump() for item in context.admin_service.list_reservations()])
```

```python
@app.post("/api/admin/reservations", response_model=ApiResponse)
def admin_create_reservation(payload: CreateReservationRequest, authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
    actor = context.require_permission(authorization, "reservation:operate")
    if payload.student_id is None:
        raise ReservationError("缺少学生 ID")
    reservation = context.admin_service.create_reservation_for_student(
        context.reservation_service,
        payload.student_id,
        payload.seat_id,
        payload.start_at(),
        payload.end_at(),
    )
    context.record_audit(actor.id, "ADMIN_RESERVATION_CREATED", "reservation", reservation.id, f"代预约学生 {payload.student_id}")
    return ApiResponse(message="代预约成功", data=to_admin_reservation_item(reservation).model_dump())
```

```python
@app.post("/api/admin/reservations/{reservation_id}/cancel", response_model=ApiResponse)
def admin_cancel_reservation(reservation_id: int, authorization: str | None = Header(default=None, alias="Authorization")) -> ApiResponse:
    actor = context.require_permission(authorization, "reservation:operate")
    reservation = context.admin_service.cancel_reservation_for_student(reservation_id)
    context.record_audit(actor.id, "ADMIN_RESERVATION_CANCELLED", "reservation", reservation.id, "管理员取消预约")
    return ApiResponse(message="取消成功", data=to_admin_reservation_item(reservation).model_dump())
```

- [ ] **Step 7: Verify GREEN**

Run the same pytest command from Step 2. Expected: pass.

- [ ] **Step 8: Commit**

```powershell
git add -- backend/tests/test_api.py backend/app/api/schemas.py backend/app/modules/admin/service.py backend/app/infrastructure/persistence/inmemory.py backend/app/api/routes/admin.py
git commit -m "feat: add admin reservation management api"
```

## Task 4: A4/A6 Frontend Admin Reservation Page

**Files:**
- Modify: `frontend/src/api/admin.ts`
- Modify: `frontend/src/types/api.ts`
- Add: `frontend/src/views/admin/AdminReservationsView.vue`
- Add: `frontend/src/modules/admin/pages/AdminReservationsPage.vue`
- Modify: `frontend/src/app/router/index.ts`
- Modify: `frontend/src/app/navigation/index.ts`

- [ ] **Step 1: Implement API types and client**

Add types to `frontend/src/types/api.ts`:

```ts
export type AdminReservationItem = ReservationItem & {
  studentName: string
  username: string
}

export type AdminReservationPayload = {
  studentId: number
  seatId: number
  date: string
  startTime: string
  endTime: string
}
```

Add methods to `frontend/src/api/admin.ts`:

```ts
listAdminReservations: (token: string) => request<AdminReservationItem[]>('/api/admin/reservations', { token }),
createAdminReservation: (token: string, payload: AdminReservationPayload) =>
  request<AdminReservationItem>('/api/admin/reservations', { method: 'POST', token, body: payload }),
cancelAdminReservation: (token: string, reservationId: number) =>
  request<AdminReservationItem>(`/api/admin/reservations/${reservationId}/cancel`, { method: 'POST', token }),
```

- [ ] **Step 2: Create admin view**

Create `frontend/src/views/admin/AdminReservationsView.vue` with:

```vue
<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { api } from '../../api'
import PageHeader from '../../components/common/PageHeader.vue'
import { useAuthStore } from '../../stores/auth'
import type { AdminReservationItem, AdminReservationPayload } from '../../types/api'

const auth = useAuthStore()
const loading = ref(false)
const dialogVisible = ref(false)
const reservations = ref<AdminReservationItem[]>([])
const filters = ref({ keyword: '', status: '' })
const form = ref<AdminReservationPayload>({
  studentId: 1,
  seatId: 101,
  date: '2026-05-01',
  startTime: '18:00',
  endTime: '20:00',
})

const filteredReservations = computed(() => reservations.value.filter((item) => {
  const keyword = filters.value.keyword.trim().toLowerCase()
  const matchesKeyword = !keyword || [item.username, item.studentName, item.seatNo, item.roomName].some((value) => value.toLowerCase().includes(keyword))
  const matchesStatus = !filters.value.status || item.status === filters.value.status
  return matchesKeyword && matchesStatus
}))

async function load() {
  loading.value = true
  try {
    reservations.value = await api.listAdminReservations(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载预约记录失败')
  } finally {
    loading.value = false
  }
}

async function submit() {
  try {
    await api.createAdminReservation(auth.token, form.value)
    ElMessage.success('代预约成功')
    dialogVisible.value = false
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '代预约失败')
  }
}

async function cancel(row: AdminReservationItem) {
  await ElMessageBox.confirm(`确定取消预约 ${row.reservationId} 吗？`, '确认操作')
  await api.cancelAdminReservation(auth.token, row.reservationId)
  ElMessage.success('预约已取消')
  await load()
}

onMounted(load)
</script>
```

Template should include a `PageHeader`, keyword/status filters, an `el-table`, create dialog, and cancel buttons for `PENDING_SIGN_IN` or `SIGNED_IN` rows.

- [ ] **Step 3: Add wrapper, route, navigation**

Create `frontend/src/modules/admin/pages/AdminReservationsPage.vue`:

```vue
<script lang="ts">
import AdminReservationsView from '../../../views/admin/AdminReservationsView.vue'

export default AdminReservationsView
</script>
```

Add `/admin/reservations` route with roles `admin` and `sysadmin`. Add navigation item:

```ts
{ label: '预约管理', description: '查看预约记录并处理代预约和取消', to: '/admin/reservations', roles: ['admin', 'sysadmin'], section: 'admin' },
```

- [ ] **Step 4: Verify frontend**

Run:

```powershell
cd frontend; npm run build
```

Expected: build succeeds.

- [ ] **Step 5: Commit**

```powershell
git add -- frontend/src/api/admin.ts frontend/src/types/api.ts frontend/src/views/admin/AdminReservationsView.vue frontend/src/modules/admin/pages/AdminReservationsPage.vue frontend/src/app/router/index.ts frontend/src/app/navigation/index.ts
git commit -m "feat: add admin reservation page"
```

## Task 5: A7 Statistics

**Files:**
- Modify: `backend/tests/test_api.py`
- Modify: `backend/app/api/routes/system.py`
- Modify: `frontend/src/api/reservations.ts`
- Modify: `frontend/src/components/stats/StatsDashboard.vue`
- Add: `frontend/src/views/admin/AdminStatsView.vue`
- Add: `frontend/src/modules/admin/pages/AdminStatsPage.vue`
- Modify: `frontend/src/app/router/index.ts`
- Modify: `frontend/src/app/navigation/index.ts`

- [ ] **Step 1: Write failing API test**

Add this test to `backend/tests/test_api.py`:

```python
def test_stats_dashboard_includes_sign_in_rate() -> None:
    client = make_client()
    student_token = login(client, "student001", "pass123")
    admin_token = login(client, "admin001", "admin123")

    reservation = client.post(
        "/api/reservations",
        json={"seatId": 101, "date": "2026-05-01", "startTime": "18:00", "endTime": "20:00"},
        headers={"Authorization": f"Bearer {student_token}"},
    ).json()["data"]
    code = client.post(
        "/api/admin/sign-codes",
        json={"roomId": 10, "date": "2026-05-01"},
        headers={"Authorization": f"Bearer {admin_token}"},
    ).json()["data"]["code"]
    client.post(
        f"/api/reservations/{reservation['reservationId']}/sign-in",
        json={"code": code, "now": "2026-05-01T17:50:00"},
        headers={"Authorization": f"Bearer {student_token}"},
    )

    response = client.get("/api/stats/dashboard", headers={"Authorization": f"Bearer {admin_token}"})

    assert response.status_code == 200
    assert response.json()["data"]["signInRate"] == 100.0
```

- [ ] **Step 2: Verify RED**

Run:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_api.py::test_stats_dashboard_includes_sign_in_rate -q
```

Expected: fail because `signInRate` is absent.

- [ ] **Step 3: Implement sign-in rate**

In `backend/app/api/routes/system.py`, add:

```python
completed_reservations = [
    reservation
    for reservation in all_reservations
    if reservation.status in ["SIGNED_IN", "NO_SHOW_CANCELLED", "CANCELLED_BY_STUDENT", "CANCELLED_BY_ADMIN"]
]
signed_in_count = len([reservation for reservation in completed_reservations if reservation.status == "SIGNED_IN"])
sign_in_rate = round((signed_in_count / len(completed_reservations) * 100) if completed_reservations else 0, 1)
```

Return `"signInRate": sign_in_rate`.

- [ ] **Step 4: Verify GREEN**

Run the same pytest command from Step 2. Expected: pass.

- [ ] **Step 5: Add frontend stats page**

Update the stats type in `frontend/src/api/reservations.ts`:

```ts
signInRate: number
```

Update `StatsDashboard.vue` to include a fifth stat card for `data.signInRate` with title `签到率`.

Create `frontend/src/views/admin/AdminStatsView.vue` that loads `api.statsDashboard(auth.token)` and renders `StatsDashboard`.

Create `frontend/src/modules/admin/pages/AdminStatsPage.vue` as a wrapper. Add `/admin/stats` route and navigation item:

```ts
{ label: '统计看板', description: '查看预约率、签到率和违约率', to: '/admin/stats', roles: ['admin', 'sysadmin'], section: 'admin' },
```

- [ ] **Step 6: Verify frontend**

Run:

```powershell
cd frontend; npm run build
```

Expected: build succeeds.

- [ ] **Step 7: Commit**

```powershell
git add -- backend/tests/test_api.py backend/app/api/routes/system.py frontend/src/api/reservations.ts frontend/src/components/stats/StatsDashboard.vue frontend/src/views/admin/AdminStatsView.vue frontend/src/modules/admin/pages/AdminStatsPage.vue frontend/src/app/router/index.ts frontend/src/app/navigation/index.ts
git commit -m "feat: add admin sign-in statistics"
```

## Task 6: M2 Runtime System Parameters

**Files:**
- Modify: `backend/tests/test_reservation_service.py`
- Modify: `backend/tests/test_signin_service.py`
- Modify: `backend/tests/test_notification_service.py`
- Modify: `backend/app/modules/reservation/service.py`
- Modify: `backend/app/modules/signin/service.py`
- Modify: `backend/app/modules/notification/service.py`
- Modify: `backend/app/modules/admin/service.py`

- [ ] **Step 1: Write failing reservation parameter test**

Add to `backend/tests/test_reservation_service.py`:

```python
def test_create_reservation_uses_runtime_max_hours_parameter() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    repo.update_system_parameter("max_reservation_hours", "6")
    service = ReservationService(repo)

    reservation = service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 5, 1, 8, 0),
        end_at=datetime(2026, 5, 1, 13, 0),
    )

    assert reservation.status == "PENDING_SIGN_IN"
```

- [ ] **Step 2: Write failing sign-in parameter test**

Add to `backend/tests/test_signin_service.py`:

```python
def test_sign_in_uses_runtime_auto_cancel_parameter() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    repo.update_system_parameter("auto_cancel_minutes", "30")
    reservation_service = ReservationService(repo)
    sign_service = SignInService(repo)
    reservation = reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 5, 1, 18, 0),
        end_at=datetime(2026, 5, 1, 20, 0),
    )
    code = sign_service.generate_room_code(room_id=10, sign_date=date(2026, 5, 1))

    signed = sign_service.sign_in(
        student_id=1,
        reservation_id=reservation.id,
        code=code.code,
        now=datetime(2026, 5, 1, 18, 20),
    )

    assert signed.status == "SIGNED_IN"
```

- [ ] **Step 3: Write failing notification parameter test**

Add to `backend/tests/test_notification_service.py`:

```python
def test_notifications_use_runtime_reminder_parameters() -> None:
    repo = InMemoryRepository()
    seed_repository(repo)
    repo.update_system_parameter("remind_before_minutes", "30")
    reservation_service = ReservationService(repo)
    notification_service = NotificationService(repo)
    reservation_service.create_reservation(
        student_id=1,
        seat_id=101,
        start_at=datetime(2026, 5, 1, 18, 0),
        end_at=datetime(2026, 5, 1, 20, 0),
    )

    notifications = notification_service.generate_due_notifications(now=datetime(2026, 5, 1, 17, 31))

    assert [notification.type for notification in notifications] == ["BEFORE_REMIND"]
```

- [ ] **Step 4: Verify RED**

Run:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_reservation_service.py::test_create_reservation_uses_runtime_max_hours_parameter backend\tests\test_signin_service.py::test_sign_in_uses_runtime_auto_cancel_parameter backend\tests\test_notification_service.py::test_notifications_use_runtime_reminder_parameters -q
```

Expected: fail because services still use constructor defaults only.

- [ ] **Step 5: Add parameter helper**

In `backend/app/modules/admin/service.py`, add module-level helper:

```python
def read_int_parameter(repo, key: str, default: int) -> int:
    try:
        value = repo.list_system_parameters().get(key)
        if value is None:
            return default
        parsed = int(value)
        return parsed if parsed > 0 else default
    except (TypeError, ValueError):
        return default
```

- [ ] **Step 6: Use helper in services**

In `ReservationService._validate_duration`:

```python
from app.modules.admin.service import read_int_parameter

max_hours = read_int_parameter(self.repo, "max_reservation_hours", self.max_reservation_hours)
if duration > timedelta(hours=max_hours):
    raise ReservationError(f"单次预约不能超过 {max_hours} 小时")
```

In `SignInService`, add private methods:

```python
def _sign_in_before_minutes(self) -> int:
    from app.modules.admin.service import read_int_parameter
    return read_int_parameter(self.repo, "sign_in_before_minutes", self.sign_in_before_minutes)

def _auto_cancel_minutes(self) -> int:
    from app.modules.admin.service import read_int_parameter
    return read_int_parameter(self.repo, "auto_cancel_minutes", self.auto_cancel_minutes)
```

Use them in `sign_in` and `auto_cancel_no_show`.

In `NotificationService`, add private methods for `remind_before_minutes` and `late_remind_minutes`, then use them in `generate_due_notifications`.

- [ ] **Step 7: Verify GREEN**

Run the same pytest command from Step 4. Expected: pass.

- [ ] **Step 8: Run targeted regression tests**

Run:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_reservation_service.py backend\tests\test_signin_service.py backend\tests\test_notification_service.py backend\tests\test_api.py -q
```

Expected: pass.

- [ ] **Step 9: Commit**

```powershell
git add -- backend/tests/test_reservation_service.py backend/tests/test_signin_service.py backend/tests/test_notification_service.py backend/app/modules/reservation/service.py backend/app/modules/signin/service.py backend/app/modules/notification/service.py backend/app/modules/admin/service.py
git commit -m "feat: apply runtime system parameters"
```

## Final Verification

- [ ] Run backend targeted suite:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend\tests\test_reservation_service.py backend\tests\test_signin_service.py backend\tests\test_notification_service.py backend\tests\test_api.py -q
```

- [ ] Run frontend build:

```powershell
cd frontend; npm run build
```

- [ ] Check git status and confirm only intentional files are modified:

```powershell
git status --short
```

Expected remaining unstaged local artifacts may include `frontend/package-lock.json` and `seat_reservation_dev.db`; do not stage them.
