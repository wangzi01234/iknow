import React, { useState, useEffect } from 'react'
import type { FC } from 'react'
import {
  Download,
  FolderOpen,
  File,
  Clock,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
} from 'lucide-react'
import { githubApi } from '@/api'
import type {
  GitHubTask,
  GitHubDirectory,
  DirectoryContent,
  DirectoryItem,
} from '@/types'
import './GitHubPage.css'

function GitHubPage() {
  const [repoUrl, setRepoUrl] = useState('https://github.com/hehonghui/awesome-english-ebooks')
  const [targetPath, setTargetPath] = useState('')
  const [localDir, setLocalDir] = useState('')
  const [tasks, setTasks] = useState<GitHubTask[]>([])
  const [localFiles, setLocalFiles] = useState<GitHubDirectory[]>([])
  const [selectedDir, setSelectedDir] = useState<string | null>(null)
  const [currentPath, setCurrentPath] = useState('')
  const [selectedDirContent, setSelectedDirContent] = useState<DirectoryContent | null>(null)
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

      // 检查是否所有任务都已完成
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
      fetchLocalFiles() // 刷新本地文件列表
    }
  }

  const fetchTasks = async () => {
    try {
      const response = await githubApi.getTasks()
      setTasks(response.tasks)

      // 检查是否有正在运行的任务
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
      const response = await githubApi.browse()
      setLocalFiles(response.directories)
    } catch (error) {
      console.error('Failed to fetch local files:', error)
    }
  }

  const fetchDirectoryContent = async (dirName: string, path = '') => {
    try {
      setLoading(true)
      const response = await githubApi.browseDirectory(dirName, path)
      setSelectedDirContent(response)
      setCurrentPath(path)
      setSelectedDir(dirName) // 确保保存正确的目录名
      setLoading(false)
    } catch (error) {
      console.error('Failed to fetch directory content:', error)
      setLoading(false)
    }
  }

  const handleFetch = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!repoUrl) {
      alert('请输入 GitHub 仓库地址')
      return
    }

    setLoading(true)
    try {
      const response = await githubApi.fetchRepo({
        repo_url: repoUrl,
        target_path: targetPath,
        local_dir: localDir,
      })

      setPollingTask(true)
      fetchTasks()

      alert(`任务已创建: ${response.task_id}`)
    } catch (error) {
      const apiError = error as { response?: { data?: { detail?: string } } }
      alert('下载失败: ' + (apiError.response?.data?.detail || 'Unknown error'))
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

  const formatSize = (bytes: number | undefined) => {
    if (!bytes) return '-'
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  const handleBreadCrumbClick = (index: number) => {
    const pathParts = currentPath.split('/').filter((p: string) => p)
    const newPath = pathParts.slice(0, index + 1).join('/')
    fetchDirectoryContent(selectedDir || '', newPath)
  }

  return (
    <div className="github-page">
      <div className="page-header">
        <div className="header-content">
          <h1 className="page-title">
            <GithubIcon />
            GitHub 资源获取
          </h1>
          <p className="page-subtitle">从 GitHub 仓库自动获取代码文件和文件夹</p>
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
              <label>GitHub 仓库地址</label>
              <input
                type="url"
                value={repoUrl}
                onChange={(e) => setRepoUrl(e.target.value)}
                placeholder="https://github.com/owner/repo"
                required
              />
              <p className="form-hint">支持标准 GitHub 仓库 URL</p>
            </div>

            <div className="form-group">
              <label>目标路径（可选）</label>
              <input
                type="text"
                value={targetPath}
                onChange={(e) => setTargetPath(e.target.value)}
                placeholder="src/components"
              />
              <p className="form-hint">留空则获取整个仓库</p>
            </div>

            <div className="form-group">
              <label>本地存储目录</label>
              <input
                type="text"
                value={localDir}
                onChange={(e) => setLocalDir(e.target.value)}
                placeholder="github"
              />
            </div>

            <button type="submit" className="btn-primary" disabled={loading}>
              {loading ? <RefreshCw className="spin" size={18} /> : <Download size={18} />}
              {loading ? '处理中...' : '开始获取'}
            </button>
          </form>
        </div>

        {/* 本地文件浏览 */}
        <div className="card local-files">
          <h2 className="card-title">
            <FolderOpen size={20} />
            本地文件浏览
          </h2>

          {selectedDirContent ? (
            <div className="directory-browser">
              <div className="breadcrumb">
                <button key="root" onClick={() => setSelectedDirContent(null)}>
                  {selectedDir}
                </button>
                {currentPath &&
                  currentPath.split('/').filter((p: string) => p).map((part: string, index: number) => (
                    <React.Fragment key={`breadcrumb-${index}`}>
                      <span key={`sep-${index}`}>/</span>
                      <button key={`btn-${index}`} onClick={() => handleBreadCrumbClick(index)}>
                        {part}
                      </button>
                    </React.Fragment>
                  ))}
              </div>

              <div className="file-list">
                {selectedDirContent.items.map((item: DirectoryItem) => (
                  <div
                    key={item.name}
                    className="file-item"
                    onClick={() => {
                      if (item.type === 'directory') {
                        const newPath = currentPath ? `${currentPath}/${item.name}` : item.name
                        fetchDirectoryContent(selectedDir || '', newPath)
                      }
                    }}
                  >
                    <div className="file-icon">
                      {item.type === 'directory' ? <FolderOpen size={20} /> : <File size={20} />}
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
                      setSelectedDir('github') // 始终使用 'github' 作为根目录
                      fetchDirectoryContent('github', dir.name) // 路径从目录名开始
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
                    <span className="task-repo">
                      {task.owner}/{task.repo}
                    </span>
                    <div className="task-status">
                      {getStatusIcon(task.status)}
                      {getStatusBadge(task.status)}
                    </div>
                  </div>
                  <div className="task-info">
                    <span className="task-path">{task.target_path || '根目录'}</span>
                  </div>
                  <div className="task-details">
                    <p className="task-message">{task.message}</p>
                    <div className="task-stats">
                      <span>{formatDate(task.created_at)}</span>
                      {task.files_downloaded > 0 && <span>{task.files_downloaded} 文件</span>}
                      {task.directories_created > 0 && (
                        <span>{task.directories_created} 目录</span>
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

const GithubIcon: FC = () => {
  return (
    <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor">
      <path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z" />
    </svg>
  )
}

export default GitHubPage
