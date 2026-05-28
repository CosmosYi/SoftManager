import type { CurrentUser, LoginResult, SystemTimeSnapshot } from '../types/api'
import { request } from './http'

export const authApi = {
  login: (username: string, password: string) =>
    request<LoginResult>('/api/auth/login', { method: 'POST', body: { username, password } }),
  me: (token: string) => request<CurrentUser>('/api/auth/me', { token }),
  systemTime: () => request<SystemTimeSnapshot>('/api/system/time'),
}
