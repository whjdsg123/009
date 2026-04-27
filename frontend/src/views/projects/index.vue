<template>
  <div class="projects-container">
    <el-card class="search-card">
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="项目名称">
          <el-input
            v-model="searchForm.search"
            placeholder="请输入项目名称/编号"
            clearable
            @keyup.enter="handleSearch"
          />
        </el-form-item>
        
        <el-form-item label="项目状态">
          <el-select v-model="searchForm.status" placeholder="请选择状态" clearable>
            <el-option
              v-for="item in statusOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="所属部门">
          <el-input
            v-model="searchForm.department"
            placeholder="请输入部门名称"
            clearable
          />
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <el-card class="table-card">
      <template #header>
        <div class="card-header">
          <span>项目列表</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新建项目
          </el-button>
        </div>
      </template>
      
      <el-table
        :data="tableData"
        style="width: 100%"
        v-loading="loading"
        @row-click="handleRowClick"
      >
        <el-table-column prop="code" label="项目编号" width="130" />
        <el-table-column prop="name" label="项目名称" min-width="180">
          <template #default="{ row }">
            <span class="project-name">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="project_manager_name" label="项目经理" width="100" />
        <el-table-column prop="status_display" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ row.status_display }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="priority_display" label="优先级" width="80">
          <template #default="{ row }">
            <el-tag :type="getPriorityType(row.priority)" size="small">
              {{ row.priority_display || row.priority }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="progress" label="进度" width="150">
          <template #default="{ row }">
            <el-progress
              :percentage="row.progress"
              :status="getProgressStatus(row.progress)"
              :stroke-width="8"
            />
          </template>
        </el-table-column>
        <el-table-column prop="budget_total" label="预算" width="120">
          <template #default="{ row }">
            ¥{{ (row.budget_total || 0).toLocaleString() }}
          </template>
        </el-table-column>
        <el-table-column prop="budget_used" label="已使用" width="120">
          <template #default="{ row }">
            <span :class="{'text-danger': (row.budget_used || 0) > (row.budget_total || 0) * 0.8}">
              ¥{{ (row.budget_used || 0).toLocaleString() }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="planned_end_date" label="计划截止" width="110">
          <template #default="{ row }">
            <span :class="{'text-danger': row.is_overdue}">
              {{ row.planned_end_date || '-' }}
            </span>
            <el-tag v-if="row.is_overdue" type="danger" size="mini" class="ml-5">逾期</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text size="small" @click.stop="viewDetail(row)">
              查看
            </el-button>
            <el-button type="primary" text size="small" @click.stop="handleEdit(row)">
              编辑
            </el-button>
            <el-dropdown @command="(cmd) => handleAction(cmd, row)">
              <el-button type="primary" text size="small">
                更多
                <el-icon><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="initiate" v-if="row.status === 'draft'">
                    立项
                  </el-dropdown-item>
                  <el-dropdown-item command="approve" v-if="row.status === 'initiating'">
                    审批通过
                  </el-dropdown-item>
                  <el-dropdown-item command="start" v-if="['approved', 'planning'].includes(row.status)">
                    启动项目
                  </el-dropdown-item>
                  <el-dropdown-item command="close" v-if="row.status === 'executing'">
                    进入收尾
                  </el-dropdown-item>
                  <el-dropdown-item command="complete" v-if="row.status === 'closing'">
                    完成项目
                  </el-dropdown-item>
                  <el-dropdown-item command="cancel" divided>
                    取消项目
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchData"
          @current-change="fetchData"
        />
      </div>
    </el-card>
    
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="700px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="100px"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目名称" prop="name">
              <el-input v-model="formData.name" placeholder="请输入项目名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目编号" prop="code">
              <el-input v-model="formData.code" placeholder="请输入项目编号" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="项目描述" prop="description">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="请输入项目描述"
          />
        </el-form-item>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目经理" prop="project_manager">
              <el-select
                v-model="formData.project_manager"
                placeholder="请选择项目经理"
                filterable
                style="width: 100%"
              >
                <el-option
                  v-for="user in userList"
                  :key="user.id"
                  :label="user.username"
                  :value="user.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目发起人" prop="sponsor">
              <el-select
                v-model="formData.sponsor"
                placeholder="请选择项目发起人"
                filterable
                style="width: 100%"
              >
                <el-option
                  v-for="user in userList"
                  :key="user.id"
                  :label="user.username"
                  :value="user.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="优先级" prop="priority">
              <el-select v-model="formData.priority" placeholder="请选择优先级" style="width: 100%">
                <el-option label="低" value="low" />
                <el-option label="中" value="medium" />
                <el-option label="高" value="high" />
                <el-option label="紧急" value="critical" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="所属部门" prop="department">
              <el-input v-model="formData.department" placeholder="请输入所属部门" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="计划开始日期" prop="planned_start_date">
              <el-date-picker
                v-model="formData.planned_start_date"
                type="date"
                placeholder="请选择开始日期"
                style="width: 100%"
                value-format="YYYY-MM-DD"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="计划结束日期" prop="planned_end_date">
              <el-date-picker
                v-model="formData.planned_end_date"
                type="date"
                placeholder="请选择结束日期"
                style="width: 100%"
                value-format="YYYY-MM-DD"
              />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="项目预算" prop="budget_total">
              <el-input-number
                v-model="formData.budget_total"
                :min="0"
                :precision="2"
                placeholder="请输入预算金额"
                style="width: 100%"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="项目分类" prop="category">
              <el-input v-model="formData.category" placeholder="请输入项目分类" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/utils/request'

const router = useRouter()

const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)

const tableData = ref([])
const userList = ref([])

const searchForm = reactive({
  search: '',
  status: '',
  department: ''
})

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const formData = reactive({
  id: null,
  name: '',
  code: '',
  description: '',
  project_manager: null,
  sponsor: null,
  priority: 'medium',
  department: '',
  planned_start_date: '',
  planned_end_date: '',
  budget_total: 0,
  category: ''
})

const formRules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入项目编号', trigger: 'blur' }]
}

const statusOptions = [
  { label: '草稿', value: 'draft' },
  { label: '立项中', value: 'initiating' },
  { label: '已批准', value: 'approved' },
  { label: '计划中', value: 'planning' },
  { label: '执行中', value: 'executing' },
  { label: '收尾中', value: 'closing' },
  { label: '已完成', value: 'completed' },
  { label: '已取消', value: 'cancelled' }
]

const dialogTitle = computed(() => isEdit.value ? '编辑项目' : '新建项目')

function getStatusType(status) {
  const map = {
    'draft': 'info',
    'initiating': 'warning',
    'approved': 'success',
    'planning': 'primary',
    'executing': 'primary',
    'closing': 'warning',
    'completed': 'success',
    'cancelled': 'danger',
    'suspended': 'warning'
  }
  return map[status] || 'info'
}

function getPriorityType(priority) {
  const map = {
    'low': 'info',
    'medium': 'warning',
    'high': 'danger',
    'critical': 'danger'
  }
  return map[priority] || 'info'
}

function getProgressStatus(progress) {
  if (progress >= 100) return 'success'
  if (progress >= 50) return ''
  return 'exception'
}

async function fetchUsers() {
  try {
    const response = await request({
      url: '/users/',
      method: 'get'
    })
    userList.value = response.results || response
  } catch (error) {
    console.error('获取用户列表失败:', error)
  }
}

async function fetchData() {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.pageSize,
      ...searchForm
    }
    
    const response = await request({
      url: '/projects/',
      method: 'get',
      params
    })
    
    tableData.value = response.results || response
    pagination.total = response.count || response.length || 0
  } catch (error) {
    console.error('获取项目列表失败:', error)
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  pagination.page = 1
  fetchData()
}

function handleReset() {
  searchForm.search = ''
  searchForm.status = ''
  searchForm.department = ''
  pagination.page = 1
  fetchData()
}

function handleCreate() {
  isEdit.value = false
  Object.assign(formData, {
    id: null,
    name: '',
    code: `PRJ${Date.now().toString().slice(-8)}`,
    description: '',
    project_manager: null,
    sponsor: null,
    priority: 'medium',
    department: '',
    planned_start_date: '',
    planned_end_date: '',
    budget_total: 0,
    category: ''
  })
  dialogVisible.value = true
}

function handleEdit(row) {
  isEdit.value = true
  Object.assign(formData, {
    id: row.id,
    name: row.name,
    code: row.code,
    description: row.description || '',
    project_manager: row.project_manager,
    sponsor: row.sponsor,
    priority: row.priority,
    department: row.department || '',
    planned_start_date: row.planned_start_date,
    planned_end_date: row.planned_end_date,
    budget_total: row.budget_total,
    category: row.category || ''
  })
  dialogVisible.value = true
}

function handleRowClick(row) {
  viewDetail(row)
}

function viewDetail(row) {
  router.push(`/projects/${row.id}`)
}

async function handleSubmit() {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (valid) {
      submitLoading.value = true
      try {
        if (isEdit.value) {
          await request({
            url: `/projects/${formData.id}/`,
            method: 'put',
            data: formData
          })
          ElMessage.success('更新成功')
        } else {
          await request({
            url: '/projects/',
            method: 'post',
            data: formData
          })
          ElMessage.success('创建成功')
        }
        dialogVisible.value = false
        fetchData()
      } catch (error) {
        console.error('提交失败:', error)
      } finally {
        submitLoading.value = false
      }
    }
  })
}

async function handleAction(cmd, row) {
  const actionMap = {
    'initiate': { url: `/projects/${row.id}/initiate/`, msg: '立项成功' },
    'approve': { url: `/projects/${row.id}/approve/`, msg: '审批通过' },
    'start': { url: `/projects/${row.id}/start/`, msg: '项目已启动' },
    'close': { url: `/projects/${row.id}/close/`, msg: '已进入收尾阶段' },
    'complete': { url: `/projects/${row.id}/complete/`, msg: '项目已完成' },
    'cancel': { url: `/projects/${row.id}/cancel/`, msg: '项目已取消' }
  }
  
  const action = actionMap[cmd]
  if (!action) return
  
  try {
    if (cmd === 'cancel') {
      await ElMessageBox.confirm('确定要取消该项目吗？', '提示', {
        type: 'warning'
      })
    }
    
    await request({
      url: action.url,
      method: 'post'
    })
    
    ElMessage.success(action.msg)
    fetchData()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('操作失败:', error)
    }
  }
}

onMounted(() => {
  fetchData()
  fetchUsers()
})
</script>

<style lang="scss" scoped>
.projects-container {
  .search-card {
    margin-bottom: 20px;
  }
  
  .search-form {
    display: flex;
    flex-wrap: wrap;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.project-name {
  color: #409eff;
  cursor: pointer;
  
  &:hover {
    text-decoration: underline;
  }
}

.text-danger {
  color: #f56c6c;
}

.ml-5 {
  margin-left: 5px;
}
</style>
