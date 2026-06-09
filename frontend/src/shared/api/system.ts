import type { SystemTimeSnapshot } from '../types/api'
import { request } from './http'

export const systemApi = {
  systemTime: () => request<SystemTimeSnapshot>('/api/system/time'),
}
