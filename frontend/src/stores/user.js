import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import request from '@/utils/request'

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem('token') || '')
  const refreshToken = ref(localStorage.getItem('refreshToken') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('userInfo') || 'null'))

  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => userInfo.value?.username || '')
  const role = computed(() => userInfo.value?.role_name || '')
  const department = computed(() => userInfo.value?.department || '')

  async function login(loginForm) {
    const response = await request({
      url: '/token/',
      method: 'post',
      data: loginForm
    })

    token.value = response.access
    refreshToken.value = response.refresh
    userInfo.value = response.user

    localStorage.setItem('token', response.access)
    localStorage.setItem('refreshToken', response.refresh)
    localStorage.setItem('userInfo', JSON.stringify(response.user))

    return response
  }

  async function logout() {
    token.value = ''
    refreshToken.value = ''
    userInfo.value = null

    localStorage.removeItem('token')
    localStorage.removeItem('refreshToken')
    localStorage.removeItem('userInfo')
  }

  async function getCurrentUser() {
    const response = await request({
      url: '/users/current/',
      method: 'get'
    })
    userInfo.value = response
    localStorage.setItem('userInfo', JSON.stringify(response))
    return response
  }

  async function changePassword(data) {
    return request({
      url: `/users/${userInfo.value.id}/change-password/`,
      method: 'post',
      data
    })
  }

  return {
    token,
    refreshToken,
    userInfo,
    isLoggedIn,
    username,
    role,
    department,
    login,
    logout,
    getCurrentUser,
    changePassword
  }
})
