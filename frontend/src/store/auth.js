import { defineStore } from 'pinia'
import { authApi } from '../api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    role: localStorage.getItem('role') || '',
    userId: Number(localStorage.getItem('userId')) || null,
    realName: localStorage.getItem('realName') || '',
  }),
  getters: {
    isLoggedIn: (s) => !!s.token,
    isAdmin: (s) => s.role === 'admin',
    isDoctor: (s) => s.role === 'doctor',
    isPatient: (s) => s.role === 'patient',
  },
  actions: {
    async login(username, password) {
      const res = await authApi.login(username, password)
      this.token = res.access_token
      this.role = res.role
      this.userId = res.user_id
      this.realName = res.real_name
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('role', res.role)
      localStorage.setItem('userId', res.user_id)
      localStorage.setItem('realName', res.real_name)
      return res
    },
    logout() {
      this.token = ''
      this.role = ''
      this.userId = null
      this.realName = ''
      localStorage.clear()
    },
    // 登录后跳转到对应角色首页
    homeRoute() {
      if (this.role === 'admin') return '/admin'
      if (this.role === 'doctor') return '/doctor'
      return '/patient'
    },
  },
})
