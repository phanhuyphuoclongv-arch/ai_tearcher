import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login, register, getUserInfo } from '../api'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('user') || 'null'))

  // 计算属性：是否已登录
  const isLoggedIn = computed(() => !!token.value && !!userInfo.value)

  // 登录
  async function loginAction(loginData) {
    try {
      const res = await login(loginData)
      token.value = res.access_token
      userInfo.value = res.user
      
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('user', JSON.stringify(res.user))
      
      return res
    } catch (error) {
      throw error
    }
  }

  // 注册
  async function registerAction(registerData) {
    try {
      const res = await register(registerData)
      return res
    } catch (error) {
      throw error
    }
  }

  // 获取用户信息
  async function fetchUserInfo() {
    try {
      const res = await getUserInfo()
      userInfo.value = res
      localStorage.setItem('user', JSON.stringify(res))
      return res
    } catch (error) {
      throw error
    }
  }

  // 登出
  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    loginAction,
    registerAction,
    fetchUserInfo,
    logout
  }
})
