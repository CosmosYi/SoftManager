import { adminApi } from './modules/admin/api'
import { assistantApi } from './modules/assistant/api'
import { authApi } from './modules/auth/api'
import { reservationApi } from './modules/student/api'

export const api = {
  ...authApi,
  ...reservationApi,
  ...adminApi,
  ...assistantApi,
}
