<template>
  <div class="profile-container">
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card class="user-card">
          <div class="user-info">
            <el-avatar :size="80" icon="User" />
            <div class="user-details">
              <h2>{{ userStore.userInfo?.username }}</h2>
              <p>{{ userStore.userInfo?.department || '未设置部门' }}</p>
              <p>{{ userStore.userInfo?.position || '未设置职位' }}</p>
              <el-tag :type="getRoleType(userStore.role)">{{ userStore.role || '未设置角色' }}</el-tag>
            </div>
          </div>
        </el-card>
        
        <el-card class="stats-card mt-20">
          <template #header>
            <span>统计概览</span>
          </template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="负责项目">
              {{ stats.projectsCount }} 个
            </el-descriptions-item>
            <el-descriptions-item label="分配任务">
              {{ stats.tasksCount }} 个
            </el-descriptions-item>
            <el-descriptions-item label="未读消息">
              {{ stats.unreadCount }} 条
            </el-descriptions-item>
            <el-descriptions-item label="待办事项">
              {{ stats.todoCount }} 个
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      
      <el-col :span="16">
        <el-card>
          <template #header>
            <el-tabs v-model="activeTab">
              <el-tab-pane label="基本信息" name="info" />
              <el-tab-pane label="修改密码" name="password" />
              <el-tab-pane label="通知设置" name="settings" />
            </el-tabs>
          </template>
          
          <div v-show="activeTab === 'info'">
            <el-form
              ref="infoFormRef"
              :model="infoForm"
              :rules="infoRules"
              label-width="100px"
              class="info-form"
            >
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="用户名">
                    <el-input v-model="infoForm.username" disabled />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="邮箱" prop="email">
                    <el-input v-model="infoForm.email" placeholder="请输入邮箱" />
                  </el-form-item>
                </el-col>
              </el-row>
              
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="手机号" prop="phone">
                    <el-input v-model="infoForm.phone" placeholder="请输入手机号" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="性别" prop="gender">
                    <el-select v-model="infoForm.gender" placeholder="请选择性别" style="width: 100%">
                      <el-option label="男" value="male" />
                      <el-option label="女" value="female" />
                      <el-option label="其他" value="other" />
                    </el-select>
                  </el-form-item>
                </el-col>
              </el-row>
              
              <el-row :gutter="20">
                <el-col :span="12">
                  <el-form-item label="部门">
                    <el-input v-model="infoForm.department" placeholder="请输入部门" />
                  </el-form-item>
                </el-col>
                <el-col :span="12">
                  <el-form-item label="职位">
                    <el-input v-model="infoForm.position" placeholder="请输入职位" />
                  </el-form-item>
                </el-col>
              </el-row>
              
              <el-form-item>
                <el-button type="primary" :loading="infoLoading" @click="handleUpdateInfo">
                  保存修改
                </el-button>
              </el-form-item>
            </el-form>
          </div>
          
          <div v-show="activeTab === 'password'">
            <el-form
              ref="passwordFormRef"
              :model="passwordForm"
              :rules="passwordRules"
              label-width="120px"
              class="password-form"
            >
              <el-form-item label="原密码" prop="old_password">
                <el-input
                  v-model="passwordForm.old_password"
                  type="password"
                  placeholder="请输入原密码"
                  show-password
                />
              </el-form-item>
              
              <el-form-item label="新密码" prop="new_password">
                <el-input
                  v-model="passwordForm.new_password"
                  type="password"
                  placeholder="请输入新密码"
                  show-password
                />
              </el-form-item>
              
              <el-form-item label="确认新密码" prop="confirm_password">
                <el-input
                  v-model="passwordForm.confirm_password"
                  type="password"
                  placeholder="请再次输入新密码"
                  show-password
                />
              </el-form-item>
              
              <el-form-item>
                <el-button type="primary" :loading="passwordLoading" @click="handleUpdatePassword">
                  修改密码
                </el-button>
              </el-form-item>
            </el-form>
          </div>
          
          <div v-show="activeTab === 'settings'">
            <el-form label-width="200px" class="settings-form">
              <el-form-item label="站内信通知">
                <el-switch v-model="settingsForm.enable_internal_notifications" />
              </el-form-item>
              
              <el-form-item label="邮件通知">
                <el-switch v-model="settingsForm.enable_email_notifications" />
              </el-form-item>
              
              <el-form-item label="短信通知">
                <el-switch v-model="settingsForm.enable_sms_notifications" />
              </el-form-item>
              
              <el-divider />
              
              <el-form-item label="项目更新通知">
                <el-switch v-model="settingsForm.enable_project_updates" />
              </el-form-item>
              
              <el-form-item label="任务更新通知">
                <el-switch v-model="settingsForm.enable_task_updates" />
              </el-form-item>
              
              <el-form-item label="里程碑提醒">
                <el-switch v-model="settingsForm.enable_milestone_reminders" />
              </el-form-item>
              
              <el-form-item label="交付物审核通知">
                <el-switch v-model="settingsForm.enable_deliverable_alerts" />
              </el-form-item>
              
              <el-form-item label="预算预警通知">
                <el-switch v-model="settingsForm.enable_budget_alerts" />
              </el-form-item>
              
              <el-form-item label="资源预约通知">
                <el-switch v-model="settingsForm.enable_resource_alerts" />
              </el-form-item>
              
              <el-form-item label="审批请求通知">
                <el-switch v-model="settingsForm.enable_approval_requests" />
              </el-form-item>
              
              <el-form-item>
                <el-button type="primary" :loading="settingsLoading" @click="handleUpdateSettings">
                  保存设置
                </el-button>
              </el-form-item>
            </el-form>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { useNotificationStore } from '@/stores/notification'
import request from '@/utils/request'

const userStore = useUserStore()
const notifStore = useNotificationStore()

const activeTab = ref('info')
const infoFormRef = ref(null)
const passwordFormRef = ref(null)
const infoLoading = ref(false)
const passwordLoading = ref(false)
const settingsLoading = ref(false)

const stats = reactive({
  projectsCount: 0,
  tasksCount: 0,
  unreadCount: 0,
  todoCount: 0
})

const infoForm = reactive({
  username: '',
  email: '',
  phone: '',
  gender: '',
  department: '',
  position: ''
})

const infoRules = {
  email: [{ type: 'email', message: '请输入正确的邮箱地址', trigger: 'blur' }]
}

const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value !== passwordForm.new_password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const passwordRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const settingsForm = reactive({
  enable_internal_notifications: true,
  enable_email_notifications: true,
  enable_sms_notifications: false,
  enable_project_updates: true,
  enable_task_updates: true,
  enable_milestone_reminders: true,
  enable_deliverable_alerts: true,
  enable_budget_alerts: true,
  enable_resource_alerts: true,
  enable_approval_requests: true,
  only_work_hours: false,
  enable_do_not_disturb: false
})

function getRoleType(role) {
  if (role === '系统管理员') return 'danger'
  if (role === '项目经理') return 'primary'
  if (role === '项目成员') return 'success'
  return 'info'
}

function loadUserInfo() {
  const user = userStore.userInfo
  if (user) {
    infoForm.username = user.username || ''
    infoForm.email = user.email || ''
    infoForm.phone = user.phone || ''
    infoForm.gender = user.gender || 'other'
    infoForm.department = user.department || ''
    infoForm.position = user.position || ''
  }
}

async function fetchSettings() {
  try {
    const response = await request({
      url: '/notifications/settings/',
      method: 'get'
    })
    Object.assign(settingsForm, response)
  } catch (error) {
    console.error('获取通知设置失败:', error)
  }
}

async function fetchStats() {
  try {
    const [projectsRes, tasksRes, notifStats, todoStats] = await Promise.all([
      request({ url: '/projects/', method: 'get', params: { only_my: true } }),
      request({ url: '/projects/tasks/', method: 'get', params: { assignee: userStore.userInfo?.id } }),
      request({ url: '/notifications/notifications/stats/', method: 'get' }),
      request({ url: '/notifications/todos/stats/', method: 'get' })
    ])
    
    stats.projectsCount = (projectsRes.results || projectsRes).length
    stats.tasksCount = (tasksRes.results || tasksRes).length
    stats.unreadCount = notifStats.unread_count || 0
    stats.todoCount = (todoStats.pending_count || 0) + (todoStats.in_progress_count || 0)
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

async function handleUpdateInfo() {
  if (!infoFormRef.value) return
  
  await infoFormRef.value.validate(async (valid) => {
    if (valid) {
      infoLoading.value = true
      try {
        await request({
          url: `/users/${userStore.userInfo.id}/`,
          method: 'patch',
          data: {
            email: infoForm.email,
            phone: infoForm.phone,
            gender: infoForm.gender,
            department: infoForm.department,
            position: infoForm.position
          }
        })
        
        await userStore.getCurrentUser()
        ElMessage.success('保存成功')
      } catch (error) {
        console.error('更新失败:', error)
      } finally {
        infoLoading.value = false
      }
    }
  })
}

async function handleUpdatePassword() {
  if (!passwordFormRef.value) return
  
  await passwordFormRef.value.validate(async (valid) => {
    if (valid) {
      passwordLoading.value = true
      try {
        await userStore.changePassword(passwordForm)
        ElMessage.success('密码修改成功')
        passwordForm.old_password = ''
        passwordForm.new_password = ''
        passwordForm.confirm_password = ''
      } catch (error) {
        console.error('密码修改失败:', error)
      } finally {
        passwordLoading.value = false
      }
    }
  })
}

async function handleUpdateSettings() {
  settingsLoading.value = true
  try {
    await request({
      url: '/notifications/settings/',
      method: 'put',
      data: settingsForm
    })
    ElMessage.success('设置保存成功')
  } catch (error) {
    console.error('更新设置失败:', error)
  } finally {
    settingsLoading.value = false
  }
}

onMounted(() => {
  loadUserInfo()
  fetchSettings()
  fetchStats()
})
</script>

<style lang="scss" scoped>
.profile-container {
  .user-card {
    .user-info {
      display: flex;
      align-items: center;
      
      .user-details {
        margin-left: 20px;
        
        h2 {
          margin: 0 0 10px;
          font-size: 20px;
          color: #303133;
        }
        
        p {
          margin: 5px 0;
          color: #909399;
          font-size: 14px;
        }
      }
    }
  }
  
  .info-form,
  .password-form,
  .settings-form {
    max-width: 600px;
  }
  
  .mt-20 {
    margin-top: 20px;
  }
}
</style>
