# 项目管理系统

一个功能完整的项目全流程管理系统，支持项目从立项、计划、执行到收尾的线上流转。

## 功能模块

### 1. 项目全流程管理
- 项目立项、审批、启动、执行、收尾、完成全流程线上流转
- 项目阶段管理（立项、计划、执行、收尾）
- 里程碑管理，支持进度跟踪和逾期提醒
- 任务管理，支持任务分配、进度更新、状态流转
- 项目成员管理
- 项目文档归集和管理

### 2. 预算与成本管控
- 成本科目管理（人力、设备、材料、服务、差旅、办公等）
- 项目预算按成本科目自动冻结
- 支出申请时比对剩余预算，超支禁止支付
- 预算冻结/解冻/支出完整流程
- 预算交易记录自动记录
- 预算预警（使用率超80%预警、超支警告）

### 3. 成果交付管理
- 交付物类型管理
- 交付物认领机制
- 成员提交交付物后系统自动查重
- 文件哈希比对查重算法
- 查重报告生成
- 项目经理审核流程
- 审核通过后入库归档
- 版本管理

### 4. 资源池与设备预约
- 资源池管理
- 资源类型管理（服务器、测试设备、软件授权、实验室等）
- 按角色分级预约规则
- 资源可用性检查
- 预约审批流程
- 使用前扫码开机
- 自动记录使用时长
- 开机/关机操作日志
- 资源使用统计

### 5. 消息通知与待办提醒
- 通知模板管理
- 站内信通知
- 邮件通知（可配置）
- 待办事项管理
- 里程碑截止提醒
- 任务逾期提醒
- 成果待审提醒
- 预算预警通知
- 通知设置（用户可自定义通知偏好）
- 免打扰设置

## 技术栈

### 后端
- **Python 3.10+**
- **Django 4.2+** - Web框架
- **Django REST Framework 3.14+** - API框架
- **Simple JWT** - JWT认证
- **PostgreSQL** - 数据库
- **django-cors-headers** - 跨域处理

### 前端
- **Vue 3.4+** - 前端框架
- **Vue Router 4** - 路由管理
- **Pinia** - 状态管理
- **Element Plus** - UI组件库
- **Axios** - HTTP客户端
- **Vite 5** - 构建工具
- **Sass** - CSS预处理器

## 项目结构

```
009/
├── manage.py                    # Django管理脚本
├── requirements.txt             # Python依赖
├── .env.example                 # 环境变量示例
├── .gitignore
├── project_management/          # Django项目配置
│   ├── __init__.py
│   ├── settings.py              # 项目设置
│   ├── urls.py                  # 主路由
│   ├── wsgi.py
│   └── asgi.py
├── apps/                        # Django应用
│   ├── __init__.py
│   ├── core/                    # 核心模块（基础模型）
│   ├── users/                   # 用户模块
│   ├── projects/                # 项目管理模块
│   ├── budgets/                 # 预算管理模块
│   ├── deliverables/            # 成果交付模块
│   ├── resources/               # 资源管理模块
│   └── notifications/           # 通知管理模块
└── frontend/                    # Vue前端项目
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.js
        ├── App.vue
        ├── assets/styles/       # 样式文件
        ├── router/              # 路由配置
        ├── stores/              # 状态管理
        ├── utils/               # 工具函数
        ├── views/               # 页面组件
        └── layouts/             # 布局组件
```

## 快速开始

### 前置要求
- Python 3.10+
- Node.js 18+
- PostgreSQL 12+

### 后端启动

1. **创建虚拟环境并安装依赖**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

2. **配置环境变量**
```bash
copy .env.example .env
# 编辑 .env 文件，配置数据库连接等信息
```

3. **创建数据库**
```sql
CREATE DATABASE project_management;
```

4. **执行数据库迁移**
```bash
python manage.py makemigrations
python manage.py migrate
```

5. **创建超级管理员**
```bash
python manage.py createsuperuser
```

6. **启动后端服务**
```bash
python manage.py runserver
```
后端服务将运行在 http://localhost:8000

### 前端启动

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **启动开发服务器**
```bash
npm run dev
```
前端服务将运行在 http://localhost:5173

### 访问系统
- 前端地址：http://localhost:5173
- 后端API：http://localhost:8000/api/
- 管理后台：http://localhost:8000/admin/

## API 文档

### 认证接口
- `POST /api/token/` - 获取JWT Token
- `POST /api/token/refresh/` - 刷新Token

### 用户接口
- `GET /api/users/` - 用户列表
- `POST /api/users/` - 创建用户
- `GET /api/users/current/` - 获取当前用户信息
- `POST /api/users/{id}/change-password/` - 修改密码

### 项目接口
- `GET /api/projects/` - 项目列表
- `POST /api/projects/` - 创建项目
- `GET /api/projects/{id}/` - 项目详情
- `PUT /api/projects/{id}/` - 更新项目
- `POST /api/projects/{id}/initiate/` - 立项
- `POST /api/projects/{id}/approve/` - 审批通过
- `POST /api/projects/{id}/start/` - 启动项目
- `POST /api/projects/{id}/close/` - 进入收尾
- `POST /api/projects/{id}/complete/` - 完成项目
- `GET /api/projects/{id}/dashboard/` - 项目仪表盘

### 预算接口
- `GET /api/budgets/categories/` - 成本科目列表
- `GET /api/budgets/budgets/` - 预算列表
- `POST /api/budgets/budgets/` - 创建预算
- `POST /api/budgets/budgets/{id}/submit/` - 提交预算
- `POST /api/budgets/budgets/{id}/approve/` - 审批预算
- `POST /api/budgets/budgets/{id}/freeze/` - 冻结预算
- `POST /api/budgets/budgets/{id}/unfreeze/` - 解冻预算
- `GET /api/budgets/expenditures/` - 支出列表
- `POST /api/budgets/expenditures/` - 创建支出申请
- `POST /api/budgets/expenditures/{id}/check-budget/` - 预算校验
- `POST /api/budgets/expenditures/{id}/approve/` - 审批支出

### 交付物接口
- `GET /api/deliverables/deliverables/` - 交付物列表
- `POST /api/deliverables/deliverables/` - 创建交付物
- `POST /api/deliverables/deliverables/{id}/submit/` - 提交交付物
- `POST /api/deliverables/deliverables/{id}/check-plagiarism/` - 查重
- `POST /api/deliverables/deliverables/{id}/submit-review/` - 提交审核
- `POST /api/deliverables/deliverables/{id}/approve/` - 审核通过
- `POST /api/deliverables/deliverables/{id}/reject/` - 审核驳回
- `POST /api/deliverables/deliverables/{id}/publish/` - 入库
- `GET /api/deliverables/claims/` - 认领列表
- `POST /api/deliverables/claims/{id}/claim/` - 认领交付物
- `POST /api/deliverables/claims/{id}/release/` - 释放认领

### 资源接口
- `GET /api/resources/pools/` - 资源池列表
- `GET /api/resources/resources/` - 资源列表
- `GET /api/resources/resources/{id}/availability/` - 检查可用性
- `GET /api/resources/reservations/` - 预约列表
- `POST /api/resources/reservations/` - 创建预约
- `POST /api/resources/reservations/{id}/approve/` - 审批预约
- `POST /api/resources/reservations/{id}/reject/` - 驳回预约
- `POST /api/resources/reservations/{id}/scan-qr/` - 扫码开机
- `POST /api/resources/reservations/{id}/power-off/` - 关机
- `POST /api/resources/qr/scan/` - 二维码扫描接口

### 通知接口
- `GET /api/notifications/notifications/` - 通知列表
- `POST /api/notifications/notifications/{id}/mark-read/` - 标记已读
- `POST /api/notifications/notifications/mark-all-read/` - 全部标记已读
- `GET /api/notifications/notifications/stats/` - 通知统计
- `GET /api/notifications/todos/` - 待办列表
- `POST /api/notifications/todos/{id}/start/` - 开始待办
- `POST /api/notifications/todos/{id}/complete/` - 完成待办
- `GET /api/notifications/todos/stats/` - 待办统计
- `GET /api/notifications/settings/` - 通知设置
- `PUT /api/notifications/settings/{id}/` - 更新通知设置

## 核心业务逻辑

### 预算管控流程
1. 创建项目预算（按成本科目）
2. 提交预算审批
3. 审批通过后预算生效
4. 冻结指定金额的预算
5. 支出申请时校验可用预算
6. 预算不足时禁止支付
7. 支付后从冻结预算中扣除

### 查重算法
- 计算文件SHA256哈希值
- 与历史交付物哈希进行比对
- 完全一致判定为100%重复
- 部分相似计算相似度百分比
- 生成查重报告

### 资源预约流程
1. 检查资源可用性
2. 检查用户角色权限（基于预约规则）
3. 创建预约申请
4. 需要审批的进入审批流程
5. 预约生效
6. 使用前扫码开机
7. 开始记录使用时长
8. 使用结束扫码关机
9. 结束记录使用时长

### 通知触发场景
- 里程碑截止前提醒
- 任务逾期提醒
- 交付物待审通知
- 预算预警通知
- 资源预约审批通知
- 审批结果通知

## 开发说明

### 添加新模块
1. 在 `apps/` 目录下创建新应用
2. 在 `project_management/settings.py` 的 `INSTALLED_APPS` 中注册
3. 创建模型、序列化器、视图、URL配置

### 前端开发规范
- 使用 Vue 3 Composition API
- 使用 Pinia 进行状态管理
- 使用 Element Plus 组件库
- 页面组件放在 `src/views/` 目录
- 公共组件放在 `src/components/` 目录

## License

MIT License
