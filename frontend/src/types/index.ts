// API Types
export interface ApiResponse<T = unknown> {
  data: T
  message?: string
}

export interface ApiError {
  detail: string
  status?: number
}

// GitHub Types
export interface GitHubTask {
  id: string
  owner: string
  repo: string
  target_path: string
  local_dir: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  message: string
  created_at: string
  files_downloaded: number
  directories_created: number
}

export interface GitHubDirectory {
  name: string
  file_count: number
  dir_count: number
  created_at: string
}

export interface DirectoryItem {
  name: string
  type: 'file' | 'directory'
  path?: string
  size?: number
}

export interface DirectoryContent {
  directory: string
  path: string
  items: DirectoryItem[]
}

// Weibo Types
export interface WeiboTask {
  id: string
  user_id: string
  user_name: string
  start_date: string
  end_date: string
  post_types: string[]
  status: 'pending' | 'running' | 'completed' | 'failed'
  message: string
  created_at: string
  posts_fetched: number
  posts_filtered: number
  markdown_files: number
}

export interface FileContent {
  filename: string
  content: string
}

// Common Types
export type TaskStatus = 'pending' | 'running' | 'completed' | 'failed'

// Component Props Types
export interface SidebarProps {
  activeModule: string
  onModuleChange: (moduleId: string) => void
}

export interface ComingSoonPageProps {
  title: string
}
