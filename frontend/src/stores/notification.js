import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import request from '@/utils/request'

export const useNotificationStore = defineStore('notification', () => {
  const unreadCount = ref(0)
  const todoPendingCount = ref(0)
  const notifications = ref([])
  const todos = ref([])

  const hasUnread = computed(() => unreadCount.value > 0)
  const hasPendingTodos = computed(() => todoPendingCount.value > 0)

  async function getStats() {
    try {
      const [notifStats, todoStats] = await Promise.all([
        request({ url: '/notifications/notifications/stats/', method: 'get' }),
        request({ url: '/notifications/todos/stats/', method: 'get' })
      ])

      unreadCount.value = notifStats.unread_count || 0
      todoPendingCount.value = (todoStats.pending_count || 0) + (todoStats.in_progress_count || 0)
    } catch (error) {
      console.error('获取通知统计失败:', error)
    }
  }

  async function getNotifications(params = {}) {
    const response = await request({
      url: '/notifications/notifications/',
      method: 'get',
      params: { is_read: false, ...params }
    })
    notifications.value = response.results || response
    return response
  }

  async function getTodos(params = {}) {
    const response = await request({
      url: '/notifications/todos/',
      method: 'get',
      params: { status: 'pending', ...params }
    })
    todos.value = response.results || response
    return response
  }

  async function markAsRead(notificationId) {
    await request({
      url: `/notifications/notifications/${notificationId}/mark-read/`,
      method: 'post'
    })
    unreadCount.value = Math.max(0, unreadCount.value - 1)
  }

  async function markAllAsRead() {
    await request({
      url: '/notifications/notifications/mark-all-read/',
      method: 'post'
    })
    unreadCount.value = 0
  }

  async function completeTodo(todoId, comments = '') {
    await request({
      url: `/notifications/todos/${todoId}/complete/`,
      method: 'post',
      data: { comments }
    })
    todoPendingCount.value = Math.max(0, todoPendingCount.value - 1)
  }

  return {
    unreadCount,
    todoPendingCount,
    notifications,
    todos,
    hasUnread,
    hasPendingTodos,
    getStats,
    getNotifications,
    getTodos,
    markAsRead,
    markAllAsRead,
    completeTodo
  }
})
