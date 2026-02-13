# IKnow - 知识集合后台管理系统

多渠道爬虫任务和功能管理系统，支持从多种来源获取知识内容。

## 项目结构

```
iknow/
├── backend/          # Python FastAPI 后端
│   ├── app/
│   │   ├── ├── api/     # API 路由 (GitHub, Weibo, Tasks)
│   │   ├── core/    # 核心配置、数据库、日志
│   │   ├── models/  # 数据模型
│   │   ├── schemas/ # Pydantic 数据结构
│   │   ├── services/ # 业务逻辑服务
│   │   └── utils/   # 工具函数
│   ├── logs/        # 日志文件
│   ├── main.py      # 应用入口
│   └── requirements.txt
├── frontend/         # React + TypeScript + Vite 前端
│   ├── src/
│   │   ├── api/     # API 调用
│   │   ├── components/  # 组件 (通用、布局)
│   │   ├── pages/   # 页面 (GitHub, Weibo, 微信公众号, RSS)
│   │   ├── theme/   # 样式主题
│   │   ├── types/   # TypeScript 类型定义
│   │   └── utils/   # 工具函数
│   └── package.json
└── download/         # 本地数据存储目录
```

## 技术栈

### 后端
- **框架**: FastAPI
- **数据库**: PostgreSQL (可选)
- **ORM**: SQLAlchemy
- **服务器**: Uvicorn
- **日志**: 自定义日志系统

### 前端
- **框架**: React 18
- **语言**: TypeScript
- **构建工具**: Vite
- **UI 库**: 自定义 CSS + Lucide Icons
- **HTTP 客户端**: Axios

## 快速开始

### 1. 后端启动

```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r requirements.txt

# 配置环境变量 (复制示例文件并修改)
cp .env.example .env

# 启动服务器
python main.py
```

后端服务将在 `http://localhost:8000` 启动

### 2. 前端启动

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务将在 `http://localhost:5173` 启动

## 功能模块

### 已实现

| 模块 | 功能描述 |
|------|----------|
| **GitHub** | 从 GitHub 仓库获取指定目录下的文件和文件夹 |
| **微博** | 微博内容获取和管理 |

### 计划中

| 模块 | 功能描述 |
|------|----------|
| **微信公众号** | 公众号文章获取和管理 |
| **RSS 订阅** | 网页 RSS 订阅和内容聚合 |

## API 端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/` | GET | API 欢迎信息 |
| `/api/health` | GET | 健康检查 |
| `/api/github/*` | - | GitHub 相关操作 |
| `/api/weibo/*` | - | 微博相关操作 |
| `/api/tasks/*` | - | 任务管理 |

## 环境配置

后端 `.env` 配置示例：

```env
# 数据库配置
DB_HOST=your_database_host
DB_PORT=5432
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=iknow
```

## 开发命令

### 后端
```bash
python main.py           # 启动开发服务器
```

### 前端
```bash
npm run dev            # 启动开发服务器
npm run build          # 生产构建
npm run preview        # 预览生产构建
npm run lint           # 代码检查
npm run typecheck      # 类型检查
```

## 许可证

MIT
