import type { CurrentUser, LoginResult } from '../../shared/types/api'
import { request } from '../../shared/api/http'
import { systemApi } from '../../shared/api/system'

export const authApi = {
  login: (username: string, password: string) =>
    request<LoginResult>('/api/auth/login', { method: 'POST', body: { username, password } }),
  me: (token: string) => request<CurrentUser>('/api/auth/me', { token }),
  systemTime: systemApi.systemTime,
}
