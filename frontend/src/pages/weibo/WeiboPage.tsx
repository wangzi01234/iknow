import React, { useState, useEffect, type FC } from 'react'
import {
  Download,
  Clock,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
} from 'lucide-react'
import { weiboApi } from '@/api'
import type { WeiboTask } from '@/types'
import './WeiboPage.css'

function WeiboPage() {
  const [userId, setUserId] = useState('')
  const [tasks, setTasks] = useState<WeiboTask[]>([])
  const [loading, setLoading] = useState(false)
  const [pollingTask, setPollingTask] = useState<boolean | null>(null)

  // 初始化加载
  useEffect(() => {
    fetchTasks()
  }, [])

  // 轮询任务状态
  useEffect(() => {
    if (pollingTask) {
      const interval = setInterval(() => {
        fetchTasks()
      }, 2000)

      const interval2 = setInterval(() => {
        checkAllTasksComplete()
      }, 1000)

      return () => {
        clearInterval(interval)
        clearInterval(interval2)
      }
    }
  }, [pollingTask])

  const checkAllTasksComplete = () => {
    const runningTasks = tasks.filter((t) => t.status === 'running' || t.status === 'pending')
    if (runningTasks.length === 0) {
      setPollingTask(null)
    }
  }

  const fetchTasks = async () => {
    try {
      const response = await weiboApi.getTasks()
      setTasks(response.tasks)

      const running = response.tasks.some((t) => t.status === 'running' || t.status === 'pending')
      if (running) {
        setPollingTask(true)
      }
    } catch (error) {
      console.error('Failed to fetch tasks:', error)
    }
  }

  const handleFetch = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!userId) {
      alert('请输入微博用户ID')
      return
    }

    setLoading(true)
    try {
      const response = await weiboApi.fetchPosts({
        user_id: userId,
      })

      setPollingTask(true)
      fetchTasks()

      alert(`任务已创建: ${response.task_id}`)
    } catch (error) {
      const apiError = error as { response?: { data?: { detail?: string } } }
      alert('获取失败: ' + (apiError.response?.data?.detail || 'Unknown error'))
    } finally {
      setLoading(false)
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle2 className="status-icon success" size={20} />
      case 'failed':
        return <AlertCircle className="status-icon error" size={20} />
      case 'running':
        return <RefreshCw className="status-icon running" size={20} />
      default:
        return <Clock className="status-icon pending" size={20} />
    }
  }

  const getStatusBadge = (status: string) => {
    const badges = {
      completed: { text: '已完成', className: 'completed' },
      failed: { text: '失败', className: 'failed' },
      running: { text: '运行中', className: 'running' },
      pending: { text: '等待中', className: 'pending' },
    }
    const badge = badges[status as keyof typeof badges] || badges.pending
    return <span className={`status-badge ${badge.className}`}>{badge.text}</span>
  }

  const formatDate = (dateString: string | undefined) => {
    if (!dateString) return '-'
    const date = new Date(dateString)
    return date.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  return (
    <div className="weibo-page">
      <div className="page-header">
        <div className="header-content">
          <h1 className="page-title">
            <WeiboIcon />
            微博内容获取
          </h1>
          <p className="page-subtitle">获取指定微博用户的博文并保存到数据库</p>
        </div>
      </div>

      <div className="page-content">
        {/* 获取表单 */}
        <div className="card fetch-form">
          <h2 className="card-title">
            <Download size={20} />
            创建新任务
          </h2>
          <form onSubmit={handleFetch}>
            <div className="form-group">
              <label>微博用户ID</label>
              <input
                type="text"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
                placeholder="例如: 123456789"
                required
              />
              <p className="form-hint">微博用户的数字ID，将获取该用户的所有微博并保存到数据库</p>
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? <RefreshCw className="spin" size={18} /> : <Download size={18} />}
              {loading ? '处理中...' : '开始获取'}
            </button>
          </form>
        </div>

        {/* 任务历史 */}
        <div className="card task-history">
          <div className="card-header">
            <h2 className="card-title">
              <Clock size={20} />
              任务历史
            </h2>
            <button onClick={fetchTasks} className="btn-icon" title="刷新">
              <RefreshCw size={18} />
            </button>
          </div>

          {tasks.length === 0 ? (
            <div className="empty-state">
              <p>暂无任务记录</p>
            </div>
          ) : (
            <div className="task-list">
              {tasks.map((task, index) => (
                <div key={task.id || `task-${index}`} className="task-item">
                  <div className="task-header">
                    <span className="task-user">
                      用户ID: {task.user_id}
                    </span>
                    <div className="task-status">
                      {getStatusIcon(task.status)}
                      {getStatusBadge(task.status)}
                    </div>
                  </div>
                  <div className="task-details">
                    <p className="task-message">{task.message}</p>
                    <div className="task-stats">
                      <span>{formatDate(task.created_at)}</span>
                      {task.posts_fetched > 0 && <span>获取 {task.posts_fetched} 条</span>}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

const WeiboIcon: FC = () => {
  return (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor">
      <path d="M12.48 2.5c-5.85 0-9.48 2.75-9.48 7.44 0 2.58 1.31 4.87 3.48 6.38-.19.72-.87 2.99-.94 3.28-.11.43.16.42.36.31l3.72-1.95c1.11.25 2.3.37 3.54.37 5.85 0 9.48-2.75 9.48-7.44S18.33 2.5 12.48 2.5z" />
    </svg>
  )
}

export default WeiboPage
