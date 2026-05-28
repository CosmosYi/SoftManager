import { defineStore } from 'pinia'
import router from '../router'
import { getDefaultRoute } from '../navigation'
import { api } from '../api'
import type { CurrentUser } from '../types/api'

type StoredAuth = {
  token: string
  userId: CurrentUser['id']
  username: CurrentUser['username']
  realName: CurrentUser['realName']
  roles: CurrentUser['roles']
  permissions: CurrentUser['permissions']
  creditScore: number
}

const STORAGE_KEY = 'seat-auth'

export const useAuthStore = defineStore('auth', {
  state: (): StoredAuth => ({
    token: '',
    userId: 0,
    username: '',
    realName: '',
    roles: [],
    permissions: [],
    creditScore: 100,
  }),
  getters: {
    isAuthenticated: (state) => Boolean(state.token),
  },
  actions: {
    persist() {
      if (!this.token) {
        localStorage.removeItem(STORAGE_KEY)
        return
      }
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          token: this.token,
          userId: this.userId,
          username: this.username,
          realName: this.realName,
          roles: this.roles,
          permissions: this.permissions,
          creditScore: this.creditScore,
        }),
      )
    },
    restore() {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (!raw) return
      const parsed = JSON.parse(raw) as StoredAuth
      this.$patch(parsed)
    },
    async login(username: string, password: string) {
      const result = await api.login(username, password)
      this.token = result.accessToken
      this.userId = result.user.id
      this.username = result.user.username
      this.realName = result.user.realName
      this.roles = result.user.roles
      this.permissions = result.user.permissions
      this.creditScore = result.user.creditScore || 100
      this.persist()
      await router.push(getDefaultRoute(this.roles))
    },
    logout() {
      this.$reset()
      this.persist()
      router.push('/login')
    },
  },
})
