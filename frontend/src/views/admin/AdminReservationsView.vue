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
const pagination = ref({
  page: 1,
  pageSize: 10,
  total: 0,
})
const filters = ref({
  keyword: '',
  status: '',
})

function todayString() {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

const form = ref<AdminReservationPayload>({
  studentId: 1,
  seatId: 101,
  date: todayString(),
  startTime: '18:00',
  endTime: '20:00',
})

const filteredReservations = computed(() => {
  const keyword = filters.value.keyword.trim().toLowerCase()
  return reservations.value.filter((item) => {
    const matchesKeyword = !keyword || [
      item.reservationId,
      item.studentId,
      item.username,
      item.studentName,
      item.seatNo,
      item.roomName,
      item.campus,
    ].some((value) => String(value).toLowerCase().includes(keyword))
    const matchesStatus = !filters.value.status || item.status === filters.value.status
    return matchesKeyword && matchesStatus
  })
})

async function load() {
  loading.value = true
  try {
    const page = await api.listAdminReservations(auth.token, pagination.value.page, pagination.value.pageSize)
    reservations.value = page.items
    pagination.value.total = page.total
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载预约记录失败')
  } finally {
    loading.value = false
  }
}

async function handlePageChange(page: number) {
  pagination.value.page = page
  await load()
}

async function handleSizeChange(pageSize: number) {
  pagination.value.page = 1
  pagination.value.pageSize = pageSize
  await load()
}

function openCreateDialog() {
  form.value = {
    studentId: 1,
    seatId: 101,
    date: todayString(),
    startTime: '18:00',
    endTime: '20:00',
  }
  dialogVisible.value = true
}

async function submit() {
  if (!form.value.studentId || !form.value.seatId || !form.value.date || !form.value.startTime || !form.value.endTime) {
    ElMessage.error('请填写完整的代预约信息')
    return
  }

  try {
    await api.createAdminReservation(auth.token, form.value)
    ElMessage.success('代预约成功')
    dialogVisible.value = false
    pagination.value.page = 1
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '代预约失败')
  }
}

async function cancel(row: AdminReservationItem) {
  try {
    await ElMessageBox.confirm(`确定取消预约 ${row.reservationId} 吗？`, '确认操作', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await api.cancelAdminReservation(auth.token, row.reservationId)
    ElMessage.success('预约已取消')
    if (reservations.value.length === 1 && pagination.value.page > 1) {
      pagination.value.page -= 1
    }
    await load()
  } catch (err) {
    if (err !== 'cancel') {
      ElMessage.error(err instanceof Error ? err.message : '取消预约失败')
    }
  }
}

function canCancel(status: string) {
  return status === 'PENDING_SIGN_IN' || status === 'SIGNED_IN'
}

function statusType(status: string) {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
    PENDING_SIGN_IN: 'warning',
    SIGNED_IN: 'success',
    CANCELLED_BY_STUDENT: 'info',
    CANCELLED_BY_ADMIN: 'info',
    NO_SHOW_CANCELLED: 'danger',
  }
  return map[status] || 'info'
}

function statusText(status: string) {
  const map: Record<string, string> = {
    PENDING_SIGN_IN: '待签到',
    SIGNED_IN: '已签到',
    CANCELLED_BY_STUDENT: '学生取消',
    CANCELLED_BY_ADMIN: '管理员取消',
    NO_SHOW_CANCELLED: '未签到取消',
  }
  return map[status] || status
}

function formatTime(value: string) {
  return value.replace('T', ' ').slice(0, 16)
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="预约管理" description="查看预约记录和签到状态，处理代预约与取消。">
      <el-button type="primary" :icon="Plus" @click="openCreateDialog">代预约</el-button>
      <el-button :icon="Refresh" @click="load">刷新</el-button>
    </PageHeader>

    <el-card shadow="never">
      <div class="admin-toolbar">
        <el-input v-model="filters.keyword" placeholder="搜索预约 / 学生 / 座位 / 自习室" clearable />
        <el-select v-model="filters.status" placeholder="状态" clearable>
          <el-option label="待签到" value="PENDING_SIGN_IN" />
          <el-option label="已签到" value="SIGNED_IN" />
          <el-option label="学生取消" value="CANCELLED_BY_STUDENT" />
          <el-option label="管理员取消" value="CANCELLED_BY_ADMIN" />
          <el-option label="未签到取消" value="NO_SHOW_CANCELLED" />
        </el-select>
      </div>

      <el-table v-loading="loading" :data="filteredReservations" stripe style="width: 100%">
        <el-table-column prop="reservationId" label="预约 ID" width="100" />
        <el-table-column label="学生" min-width="160">
          <template #default="{ row }">
            <div class="primary-cell">{{ row.studentName || row.username }}</div>
            <div class="secondary-cell">ID {{ row.studentId }} · {{ row.username }}</div>
          </template>
        </el-table-column>
        <el-table-column label="座位" min-width="190">
          <template #default="{ row }">
            <div class="primary-cell">{{ row.roomName }} {{ row.seatNo }}</div>
            <div class="secondary-cell">{{ row.campus }} / {{ row.building }} / {{ row.roomNo }}</div>
          </template>
        </el-table-column>
        <el-table-column label="时间" min-width="220">
          <template #default="{ row }">
            {{ formatTime(row.startTime) }} - {{ formatTime(row.endTime) }}
          </template>
        </el-table-column>
        <el-table-column label="签到状态" width="120">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              size="small"
              type="warning"
              :disabled="!canCancel(row.status)"
              @click="cancel(row)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>

        <template #empty>
          <el-empty description="当前还没有预约记录" :image-size="120" />
        </template>
      </el-table>

      <div class="pagination-row">
        <el-pagination
          background
          layout="total, sizes, prev, pager, next"
          :total="pagination.total"
          :current-page="pagination.page"
          :page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" title="代预约" width="520px">
      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="学生 ID" required>
              <el-input-number v-model="form.studentId" :min="1" style="width: 100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="座位 ID" required>
              <el-input-number v-model="form.seatId" :min="1" style="width: 100%;" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="日期" required>
          <el-date-picker
            v-model="form.date"
            type="date"
            value-format="YYYY-MM-DD"
            format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="开始时间" required>
              <el-time-picker v-model="form.startTime" value-format="HH:mm" format="HH:mm" style="width: 100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="结束时间" required>
              <el-time-picker v-model="form.endTime" value-format="HH:mm" format="HH:mm" style="width: 100%;" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.admin-toolbar {
  display: grid;
  grid-template-columns: minmax(260px, 2fr) minmax(160px, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.primary-cell {
  font-weight: 600;
  color: #111827;
}

.secondary-cell {
  margin-top: 4px;
  font-size: 12px;
  color: #6b7280;
}

.pagination-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

@media (max-width: 760px) {
  .admin-toolbar {
    grid-template-columns: 1fr;
  }

  .pagination-row {
    justify-content: flex-start;
    overflow-x: auto;
  }
}
</style>
