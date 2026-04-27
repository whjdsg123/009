<template>
  <div class="dashboard-container">
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-info">
              <div class="stats-value">{{ stats.projects.total }}</div>
              <div class="stats-label">项目总数</div>
            </div>
            <div class="stats-icon project-icon">
              <el-icon :size="32"><Folder /></el-icon>
            </div>
          </div>
          <div class="stats-footer">
            <span>进行中: {{ stats.projects.in_progress }}</span>
            <span>已完成: {{ stats.projects.completed }}</span>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-info">
              <div class="stats-value">{{ stats.tasks.total }}</div>
              <div class="stats-label">任务总数</div>
            </div>
            <div class="stats-icon task-icon">
              <el-icon :size="32"><List /></el-icon>
            </div>
          </div>
          <div class="stats-footer">
            <span>待处理: {{ stats.tasks.pending }}</span>
            <span>已逾期: {{ stats.tasks.overdue }}</span>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-info">
              <div class="stats-value">¥{{ stats.budgets.total.toLocaleString() }}</div>
              <div class="stats-label">预算总额</div>
            </div>
            <div class="stats-icon budget-icon">
              <el-icon :size="32"><Money /></el-icon>
            </div>
          </div>
          <div class="stats-footer">
            <span>已使用: ¥{{ stats.budgets.used.toLocaleString() }}</span>
            <span>剩余: ¥{{ stats.budgets.remaining.toLocaleString() }}</span>
          </div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card class="stats-card" shadow="hover">
          <div class="stats-content">
            <div class="stats-info">
              <div class="stats-value">{{ stats.notifications.total }}</div>
              <div class="stats-label">消息通知</div>
            </div>
            <div class="stats-icon notif-icon">
              <el-icon :size="32"><Bell /></el-icon>
            </div>
          </div>
          <div class="stats-footer">
            <span>未读: {{ stats.notifications.unread }}</span>
            <span>待办: {{ stats.notifications.todos }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card class="dashboard-card">
          <template #header>
            <div class="card-header">
              <span>最近项目</span>
              <el-button type="primary" text @click="goToProjects">查看全部</el-button>
            </div>
          </template>
          
          <el-table :data="recentProjects" style="width: 100%" v-loading="loading">
            <el-table-column prop="code" label="项目编号" width="120" />
            <el-table-column prop="name" label="项目名称" min-width="200" />
            <el-table-column prop="status_display" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ row.status_display }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="progress" label="进度" width="150">
              <template #default="{ row }">
                <el-progress :percentage="row.progress" :status="getProgressStatus(row.progress)" :stroke-width="8" />
              </template>
            </el-table-column>
            <el-table-column prop="planned_end_date" label="计划截止" width="120" />
            <el-table-column label="操作" width="100" fixed="right">
              <template #default="{ row }">
                <el-button type="primary" text @click="viewProject(row)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :span="8">
        <el-card class="dashboard-card">
          <template #header>
            <div class="card-header">
              <span>待办事项</span>
            </div>
          </template>
          
          <div class="todo-list" v-loading="loading">
            <div class="todo-item" v-for="item in recentTodos" :key="item.id" @click="viewTodo(item)">
              <div class="todo-content">
                <div class="todo-title">{{ item.title }}</div>
                <div class="todo-meta">
                  <el-tag :type="item.is_overdue ? 'danger' : 'info'" size="small">
                    {{ item.due_date ? `截止: ${item.due_date}` : '无截止日期' }}
                  </el-tag>
                  <el-tag :type="getPriorityType(item.priority)" size="small">
                    {{ getPriorityText(item.priority) }}
                  </el-tag>
                </div>
              </div>
            </div>
            <el-empty v-if="recentTodos.length === 0" description="暂无待办事项" />
          </div>
        </el-card>
        
        <el-card class="dashboard-card mt-20">
          <template #header>
            <div class="card-header">
              <span>里程碑提醒</span>
            </div>
          </template>
          
          <div class="milestone-list" v-loading="loading">
            <div class="milestone-item" v-for="item in upcomingMilestones" :key="item.id">
              <el-timeline>
                <el-timeline-item
                  :timestamp="item.planned_date"
                  placement="top"
                  :type="item.is_overdue ? 'danger' : 'primary'"
                >
                  <h4>{{ item.name }}</h4>
                  <p>{{ item.project_name || '项目里程碑' }}</p>
                  <el-tag :type="item.is_overdue ? 'danger' : 'warning'" size="small" v-if="!item.is_completed">
                    {{ item.is_overdue ? '已逾期' : '即将到期' }}
                  </el-tag>
                  <el-tag type="success" size="small" v-else>已完成</el-tag>
                </el-timeline-item>
              </el-timeline>
            </div>
            <el-empty v-if="upcomingMilestones.length === 0" description="暂无里程碑提醒" />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/utils/request'

const router = useRouter()
const loading = ref(false)

const stats = reactive({
  projects: { total: 0, in_progress: 0, completed: 0 },
  tasks: { total: 0, pending: 0, overdue: 0 },
  budgets: { total: 0, used: 0, remaining: 0 },
  notifications: { total: 0, unread: 0, todos: 0 }
})

const recentProjects = ref([])
const recentTodos = ref([])
const upcomingMilestones = ref([])

async function fetchStats() {
  try {
    const [projectsRes, tasksRes] = await Promise.all([
      request({ url: '/projects/', method: 'get' }),
      request({ url: '/projects/tasks/', method: 'get' })
    ])
    
    const projects = projectsRes.results || projectsRes
    const tasks = tasksRes.results || tasksRes
    
    stats.projects.total = projects.length || 0
    stats.projects.in_progress = projects.filter(p => p.status === 'executing').length
    stats.projects.completed = projects.filter(p => p.status === 'completed').length
    
    stats.tasks.total = tasks.length || 0
    stats.tasks.pending = tasks.filter(t => t.status === 'todo' || t.status === 'in_progress').length
    stats.tasks.overdue = tasks.filter(t => t.is_overdue).length
    
    stats.budgets.total = projects.reduce((sum, p) => sum + (p.budget_total || 0), 0)
    stats.budgets.used = projects.reduce((sum, p) => sum + (p.budget_used || 0), 0)
    stats.budgets.remaining = stats.budgets.total - stats.budgets.used
    
    recentProjects.value = projects.slice(0, 5)
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

async function fetchTodos() {
  try {
    const response = await request({
      url: '/notifications/todos/',
      method: 'get',
      params: { status: 'pending' }
    })
    
    recentTodos.value = (response.results || response).slice(0, 5)
    stats.notifications.todos = (response.results || response).length
  } catch (error) {
    console.error('获取待办事项失败:', error)
  }
}

async function fetchMilestones() {
  try {
    const response = await request({
      url: '/projects/milestones/',
      method: 'get'
    })
    
    const milestones = response.results || response
    upcomingMilestones.value = milestones
      .filter(m => !m.is_completed)
      .slice(0, 5)
  } catch (error) {
    console.error('获取里程碑失败:', error)
  }
}

function getStatusType(status) {
  const statusMap = {
    'draft': 'info',
    'initiating': 'warning',
    'approved': 'success',
    'planning': 'primary',
    'executing': 'primary',
    'closing': 'warning',
    'completed': 'success',
    'cancelled': 'danger'
  }
  return statusMap[status] || 'info'
}

function getProgressStatus(progress) {
  if (progress >= 100) return 'success'
  if (progress >= 50) return ''
  return 'exception'
}

function getPriorityType(priority) {
  const priorityMap = {
    'low': 'info',
    'medium': 'warning',
    'high': 'danger',
    'critical': 'danger'
  }
  return priorityMap[priority] || 'info'
}

function getPriorityText(priority) {
  const priorityMap = {
    'low': '低',
    'medium': '中',
    'high': '高',
    'critical': '紧急'
  }
  return priorityMap[priority] || priority
}

function goToProjects() {
  router.push('/projects')
}

function viewProject(row) {
  router.push(`/projects/${row.id}`)
}

function viewTodo(item) {
  router.push('/todos')
}

onMounted(() => {
  fetchStats()
  fetchTodos()
  fetchMilestones()
})
</script>

<style lang="scss" scoped>
.dashboard-container {
  .stats-row {
    margin-bottom: 20px;
  }
}

.stats-card {
  .stats-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .stats-info {
    .stats-value {
      font-size: 28px;
      font-weight: bold;
      color: #303133;
    }
    
    .stats-label {
      font-size: 14px;
      color: #909399;
      margin-top: 5px;
    }
  }
  
  .stats-icon {
    width: 60px;
    height: 60px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    
    &.project-icon {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    &.task-icon {
      background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    }
    
    &.budget-icon {
      background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    }
    
    &.notif-icon {
      background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
    }
  }
  
  .stats-footer {
    margin-top: 15px;
    padding-top: 15px;
    border-top: 1px solid #ebeef5;
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    color: #909399;
  }
}

.dashboard-card {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-weight: 500;
  }
}

.todo-list {
  .todo-item {
    padding: 12px;
    border-bottom: 1px solid #ebeef5;
    cursor: pointer;
    transition: background-color 0.2s;
    
    &:hover {
      background-color: #f5f7fa;
    }
    
    &:last-child {
      border-bottom: none;
    }
    
    .todo-title {
      font-size: 14px;
      color: #303133;
      margin-bottom: 8px;
    }
    
    .todo-meta {
      display: flex;
      gap: 8px;
    }
  }
}

.milestone-list {
  :deep(.el-timeline) {
    padding: 0;
    margin: 0;
  }
  
  :deep(.el-timeline-item) {
    h4 {
      margin: 0 0 5px;
      font-size: 14px;
      color: #303133;
    }
    
    p {
      margin: 0 0 5px;
      font-size: 12px;
      color: #909399;
    }
  }
}

.mt-20 {
  margin-top: 20px;
}
</style>
