import { defineStore } from 'pinia'
import router from '../../app/router'
import { getDefaultRoute } from '../../app/navigation'
import { authApi } from './api'
import { clearStoredAuth, readStoredAuth, writeStoredAuth } from './storage'
import type { StoredAuth } from './storage'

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
        clearStoredAuth()
        return
      }
      writeStoredAuth({
        token: this.token,
        userId: this.userId,
        username: this.username,
        realName: this.realName,
        roles: this.roles,
        permissions: this.permissions,
        creditScore: this.creditScore,
      })
    },
    restore() {
      const parsed = readStoredAuth()
      if (!parsed) return
      this.$patch(parsed)
    },
    async login(username: string, password: string) {
      const result = await authApi.login(username, password)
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
