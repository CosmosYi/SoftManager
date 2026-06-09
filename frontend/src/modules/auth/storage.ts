import type { CurrentUser } from '../../shared/types/api'

export type StoredAuth = {
  token: string
  userId: CurrentUser['id']
  username: CurrentUser['username']
  realName: CurrentUser['realName']
  roles: CurrentUser['roles']
  permissions: CurrentUser['permissions']
  creditScore: number
}

export const AUTH_STORAGE_KEY = 'seat-auth'

function getLocalStorage(): Storage | null {
  return globalThis.localStorage ?? null
}

export function readStoredAuth(): StoredAuth | null {
  const storage = getLocalStorage()
  if (!storage) return null

  const raw = storage.getItem(AUTH_STORAGE_KEY)
  if (!raw) return null

  try {
    return JSON.parse(raw) as StoredAuth
  } catch {
    storage.removeItem(AUTH_STORAGE_KEY)
    return null
  }
}

export function writeStoredAuth(auth: StoredAuth): void {
  getLocalStorage()?.setItem(AUTH_STORAGE_KEY, JSON.stringify(auth))
}

export function clearStoredAuth(): void {
  getLocalStorage()?.removeItem(AUTH_STORAGE_KEY)
}
