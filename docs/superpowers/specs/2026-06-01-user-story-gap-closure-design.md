# User Story Gap Closure Design

## Context

Review1 identifies several user stories that are only partially covered by the current implementation. This design closes the remaining non-A2 gaps while keeping the existing FastAPI + Vue structure intact. Story A2, overnight opening, is intentionally out of scope for this pass.

## Scope

- S2: Student seat search must include campus and self-study room filters in addition to date, time, power, and window options.
- A4: Admins must be able to view reservation records and their sign-in state.
- A6: Admins must be able to create a reservation for a student and cancel a student's reservation for special handling.
- A7: Admins must be able to see reservation rate, sign-in rate, and violation rate statistics.
- M2: System parameters for max reservation hours, reminder timing, and sign-in grace timing must drive runtime behavior instead of remaining display-only settings.

## Approach

Use the existing service boundaries instead of adding a new subsystem. Reservation search stays in `ReservationService`; admin reservation operations are added to `AdminService` and exposed through `backend/app/api/routes/admin.py`; dashboard metrics remain under `/api/stats/dashboard`; parameter reads are centralized behind small helpers in the services that already enforce those rules.

This keeps behavior close to the domain code that already owns it, limits frontend changes to existing admin/student views, and avoids a broad refactor while still making the missing user stories observable in tests.

## Backend Design

S2 adds optional `campus` and `room_id` query parameters to `/api/seats/search`. The reservation service filters after resolving the seat's room, so room status, department visibility, opening rule checks, and conflict checks still apply in one path.

A4 adds an admin reservation listing endpoint. It returns the same core reservation fields as the student endpoints plus enough user and room context for an admin table. The reservation `status` remains the canonical sign-in state: `PENDING_SIGN_IN`, `SIGNED_IN`, `NO_SHOW_CANCELLED`, and cancellation statuses are shown directly.

A6 adds admin create and cancel endpoints. Admin create uses the same reservation validation as a student's own reservation, but the acting user is authorized with `reservation:operate` and the target student comes from the request body. Admin cancellation only allows active reservations to be cancelled and records an audit log with an admin-specific status.

A7 extends `/api/stats/dashboard` with `signInRate`. The rate is computed as signed-in reservations divided by all reservations that reached a terminal or sign-in state. Existing reservation and violation rates remain backward compatible.

M2 makes these parameter keys active:

- `max_reservation_hours`: controls reservation duration validation.
- `remind_before_minutes`: controls before-start reminder generation.
- `late_remind_minutes`: controls late reminder generation.
- `auto_cancel_minutes`: controls sign-in latest time and auto-cancel grace period.

Invalid or missing parameter values fall back to existing defaults so deployment remains stable.

## Frontend Design

The student seat search page adds campus and room selectors above the existing preference filters. Room options come from the existing room list API, and filtering still works if a student does not choose either field.

The admin area gets a reservation management page linked from navigation. The page supports scanning reservation records, filtering by student or status, creating a reservation for a student, and cancelling active reservations. It reuses existing Element Plus table and dialog patterns from the room and seat admin pages.

The admin statistics page reuses the existing `StatsDashboard` component with a new sign-in rate metric. It is linked in admin navigation for both `admin` and `sysadmin`.

## Testing Strategy

Tests are added before each implementation step in existing tracked test files because new test source files are ignored by repository policy. Backend tests cover service and API behavior for each story. Frontend changes are covered with type checking and focused API/client tests where existing tracked test files are available; otherwise the build serves as the regression check.

Each logical story closure is committed separately after its tests pass. Runtime artifacts such as local SQLite databases and package lock churn are not staged.

## Risks

Admin reservation operations must not bypass existing student eligibility, room scope, opening rule, conflict, or credit-score checks. Reusing `ReservationService.create_reservation` avoids that risk.

Parameter-driven behavior can become surprising if values are malformed. Runtime reads therefore parse integers defensively and keep the current hardcoded defaults as fallback values.

The current in-memory repository lacks a full `list_reservations` method while the SQLAlchemy repository has one. This must be aligned before stats and admin reservation listing can be stable in both test and local modes.
