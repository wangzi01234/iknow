import apiClient from '../client'
import type { WeiboTask, GitHubDirectory, DirectoryContent, FileContent } from '@/types'

const WEIBO_API = '/weibo'

export const weiboApi = {
  // Fetch Weibo posts
  fetchPosts: async (params: {
    user_id: string
    user_name: string
    start_date?: string
    end_date?: string
    post_types?: string[]
  }) => {
    const response = await apiClient.post<{ task_id: string }>(`${WEIBO_API}/fetch`, params)
    return response.data
  },

  // Get tasks
  getTasks: async () => {
    const response = await apiClient.get<{ tasks: WeiboTask[] }>(`${WEIBO_API}/tasks`)
    return response.data
  },

  // Browse local directories
  browse: async () => {
    const response = await apiClient.get<{ directories: GitHubDirectory[] }>(`${WEIBO_API}/browse`)
    return response.data
  },

  // Browse directory content
  browseDirectory: async (dirName: string, path: string = '') => {
    const response = await apiClient.get<DirectoryContent>(`${WEIBO_API}/browse/${dirName}`, {
      params: { path },
    })
    return response.data
  },

  // Get file content
  getFileContent: async (userId: string, filename: string) => {
    const response = await apiClient.get<FileContent>(`${WEIBO_API}/file/${userId}/${filename}`)
    return response.data
  },
}
