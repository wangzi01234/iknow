import React, { useState, useEffect, type FC } from 'react'
import {
  Download,
  FolderOpen,
  File,
  Clock,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  FileText,
  Image,
  Video,
  Type,
  type LucideIcon,
} from 'lucide-react'
import { weiboApi } from '@/api'
import type {
  WeiboTask,
  GitHubDirectory,
  DirectoryContent,
} from '@/types'
import './WeiboPage.css'

interface PostType {
  id: string
  label: string
  icon: LucideIcon
  description: string
}

// 博文类型选项
const POST_TYPES: PostType[] = [
  { id: 'text', label: '文字', icon: Type, description: '纯文字微博' },
  { id: 'image', label: '图片', icon: Image, description: '带图片的微博' },
  { id: 'video', label: '视频', icon: Video, description: '带视频的微博' },
  { id: 'article', label: '文章', icon: FileText, description: '长文章微博' },
]

function WeiboPage() {
  const [userId, setUserId] = useState('')
  const [userName, setUserName] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [selectedPostTypes, setSelectedPostTypes] = useState<string[]>([])
  const [tasks, setTasks] = useState<WeiboTask[]>([])
  const [localFiles, setLocalFiles] = useState<GitHubDirectory[]>([])
  const [selectedDir, setSelectedDir] = useState<string | null>(null)
  const [currentPath, setCurrentPath] = useState('')
  const [selectedDirContent, setSelectedDirContent] = useState<DirectoryContent | null>(null)
  const [selectedFileContent, setSelectedFileContent] = useState<{
    filename: string
    content: string
  } | null>(null)
  const [loading, setLoading] = useState(false)
  const [pollingTask, setPollingTask] = useState<boolean | null>(null)

  // 初始化加载
  useEffect(() => {
    fetchTasks()
    fetchLocalFiles()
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
      fetchLocalFiles()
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

  const fetchLocalFiles = async () => {
    try {
      const response = await weiboApi.browse()
      setLocalFiles(response.directories)
    } catch (error) {
      console.error('Failed to fetch local files:', error)
    }
  }

  const fetchDirectoryDirectoryContent = async (dirName: string, path = '') => {
    try {
      setLoading(true)
      const response = await weiboApi.browseDirectory(dirName, path)
      setSelectedDirContent(response)
      setCurrentPath(path)
      setSelectedDir(dirName)
      setSelectedFileContent(null)
      setLoading(false)
    } catch (error) {
      console.error('Failed to fetch directory content:', error)
      setLoading(false)
    }
  }

  const fetchFileContent = async (userId: string, filename: string) => {
    try {
      setLoading(true)
      const response = await weiboApi.getFileContent(userId, filename)
      setSelectedFileContent(response)
      setLoading(false)
    } catch (error) {
      console.error('Failed to fetch file content:', error)
      setLoading(false)
    }
  }

  const handleFetch = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!userId) {
      alert('请输入微博用户ID')
      return
    }
    if (!userName) {
      alert('请输入微博用户名')
      return
    }

    setLoading(true)
    try {
      const response = await weiboApi.fetchPosts({
        user_id: userId,
        user_name: userName,
        start_date: startDate,
        end_date: endDate,
        post_types: selectedPostTypes,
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

  const togglePostType = (typeId: string) => {
    setSelectedPostTypes((prev) =>
      prev.includes(typeId)
        ? prev.filter((t) => t !== typeId)
        : [...prev, typeId],
    )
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

  const formatSize = (bytes: number | undefined) => {
    if (!bytes) return '-'
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  const handleBreadCrumbClick = (index: number) => {
    const pathParts = currentPath.split('/').filter((p) => p)
    const newPath = pathParts.slice(0, index + 1).join('/')
    fetchDirectoryDirectoryContent(selectedDir || '', newPath)
  }

  const getPostTypeIcon = (typeId: string) => {
    const type = POST_TYPES.find((t) => t.id === typeId)
    return type ? React.createElement(type.icon, { size: 16 }) : <Type size={16} />
  }

  const getPostTypeLabel = (typeId: string) => {
    const type = POST_TYPES.find((t) => t.id === typeId)
    return type ? type.label : typeId
  }

  return (
    <div className="weibo-page">
      <div className="page-header">
        <div className="header-content">
          <h1 className="page-title">
            <WeiboIcon />
            微博内容获取
          </h1>
          <p className="page-subtitle">获取指定微博用户的博文并保存为Markdown文件</p>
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
            <div className="form-row">
              <div className="form-group">
                <label>微博用户ID</label>
                <input
                  type="text"
                  value={userId}
                  onChange={(e) => setUserId(e.target.value)}
                  placeholder="例如: 123456789"
                  required
                />
                <p className="form-hint">微博用户的数字ID</p>
              </div>

              <div className="form-group">
                <label>用户昵称</label>
                <input
                  type="text"
                  value={userName}
                  onChange={(e) => setUserName(e.target.value)}
                  placeholder="例如: 张三"
                  required
                />
                <p className="form-hint">用于生成文件名和标题</p>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>开始日期（可选）</label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label>结束日期（可选）</label>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                />
              </div>
            </div>

            <div className="form-group">
              <label>博文类型筛选</label>
              <div className="post-types-selector">
                {POST_TYPES.map((type) => (
                  <button
                    key={type.id}
                    type="button"
                    className={`post-type-button ${selectedPostTypes.includes(type.id) ? 'selected' : ''}`}
                    onClick={() => togglePostType(type.id)}
                  >
                    <div className="post-type-icon">
                      <type.icon size={18} />
                    </div>
                    <div className="post-type-info">
                      <span className="post-type-label">{type.label}</span>
                      <span className="post-type-desc">{type.description}</span>
                    </div>
                    {selectedPostTypes.includes(type.id) && (
                      <CheckCircle2 size={16} className="check-icon" />
                    )}
                  </button>
                ))}
              </div>
              <p className="form-hint">不选择则获取所有类型的博文</p>
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? <RefreshCw className="spin" size={18} /> : <Download size={18} />}
              {loading ? '处理中...' : '开始获取'}
            </button>
          </form>
        </div>

        {/* Markdown文件浏览 */}
        <div className="card markdown-browser">
          <h2 className="card-title">
            <FileText size={20} />
            Markdown文件浏览
          </h2>

          {selectedFileContent ? (
            <div className="file-viewer">
              <div className="file-viewer-header">
                <button
                  className="btn-back"
                  onClick={() => {
                    setSelectedFileContent(null)
                    setSelectedDirContent(selectedDirContent)
                  }}
                >
                  <RefreshCw size={16} />
                  返回列表
                </button>
                <span className="file-viewer-title">{selectedFileContent.filename}</span>
              </div>
              <div className="markdown-content">
                <pre>{selectedFileContent.content}</pre>
              </div>
            </div>
          ) : selectedDirContent ? (
            <div className="directory-browser">
              <div className="breadcrumb">
                <button
                  onClick={() => {
                    setSelectedDirContent(null)
                    setCurrentPath('')
                  }}
                >
                  {selectedDir}
                </button>
                {currentPath &&
                  currentPath.split('/').filter((p) => p).map((part, index) => (
                    <React.Fragment key={`breadcrumb-${index}`}>
                      <span>/</span>
                      <button onClick={() => handleBreadCrumbClick(index)}>{part}</button>
                    </React.Fragment>
                  ))}
              </div>

              <div className="file-list">
                {selectedDirContent.items.map((item) => (
                  <div
                    key={item.name}
                    className="file-item"
                    onClick={() => {
                      if (item.type === 'file' && item.name.endsWith('.md')) {
                        const user_id = item.path?.split('/')[0]
                        if (user_id) {
                          fetchFileContent(user_id, item.name)
                        }
                      } else if (item.type === 'directory') {
                        const newPath = currentPath ? `${currentPath}/${item.name}` : item.name
                        fetchDirectoryDirectoryContent(selectedDir || '', newPath)
                      }
                    }}
                  >
                    <div className="file-icon">
                      {item.type === 'directory' ? (
                        <FolderOpen size={20} />
                      ) : item.name.endsWith('.md') ? (
                        <FileText size={20} />
                      ) : (
                        <File size={20} />
                      )}
                    </div>
                    <div className="file-info">
                      <span className="file-name">{item.name}</span>
                      <span className="file-meta">
                        {item.type === 'file' ? formatSize(item.size) : '目录'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="local-files-list">
              {localFiles.length === 0 ? (
                <div className="empty-state">
                  <p>暂无本地文件</p>
                </div>
              ) : (
                localFiles.map((dir) => (
                  <div
                    key={dir.name}
                    className="local-file-item"
                    onClick={() => {
                      setSelectedDir('weibo')
                      fetchDirectoryDirectoryContent('weibo', dir.name)
                    }}
                  >
                    <div className="file-icon">
                      <FolderOpen size={24} />
                    </div>
                    <div className="file-info">
                      <span className="file-name">{dir.name}</span>
                      <div className="file-meta">
                        <span>{dir.file_count} 文件</span>
                        <span>{dir.dir_count} 目录</span>
                        <span>{formatDate(dir.created_at)}</span>
                      </div>
                    </div>
                    <button className="btn-icon" title="浏览">
                      <FolderOpen size={18} />
                    </button>
                  </div>
                ))
              )}
            </div>
          )}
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
                      {task.user_name} (@{task.user_id})
                    </span>
                    <div className="task-status">
                      {getStatusIcon(task.status)}
                      {getStatusBadge(task.status)}
                    </div>
                  </div>
                  <div className="task-info">
                    <span className="task-date-diff">
                      {task.start_date || task.end_date
                        ? `${task.start_date || '-'} ~ ${task.end_date || '-'}`
                        : '全部日期'}
                    </span>
                  </div>
                  {task.post_types && task.post_types.length > 0 && (
                    <div className="task-types">
                      {task.post_types.map((typeId) => (
                        <span key={typeId} className="task-type-tag">
                          {getPostTypeIcon(typeId)}
                          {getPostTypeLabel(typeId)}
                        </span>
                      ))}
                    </div>
                  )}
                  <div className="task-details">
                    <p className="task-message">{task.message}</p>
                    <div className="task-stats">
                      <span>{formatDate(task.created_at)}</span>
                      {task.posts_fetched > 0 && <span>获取 {task.posts_fetched} 条</span>}
                      {task.posts_filtered > 0 && <span>筛选 {task.posts_filtered} 条</span>}
                      {task.markdown_files > 0 && (
                        <span>保存 {task.markdown_files} 个MD文件</span>
                      )}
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
