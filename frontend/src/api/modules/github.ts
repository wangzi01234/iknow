import apiClient from '../client'
import type { GitHubTask, GitHubDirectory, DirectoryContent } from '@/types'

const GITHUB_API = '/github'

export const githubApi = {
  // Fetch GitHub repository
  fetchRepo: async (params: {
    repo_url: string
    target_path?: string
    local_dir?: string
  }) => {
    const response = await apiClient.post<{ task_id: string }>(`${GITHUB_API}/fetch`, params)
    return response.data
  },

  // Get tasks
  getTasks: async () => {
    const response = await apiClient.get<{ tasks: GitHubTask[] }>(`${GITHUB_API}/tasks`)
    return response.data
  },

  // Browse local directories
  browse: async () => {
    const response = await apiClient.get<{ directories: GitHubDirectory[] }>(`${GITHUB_API}/browse`)
    return response.data
  },

  // Browse directory content
  browseDirectory: async (dirName: string, path: string = '') => {
    const response = await apiClient.get<DirectoryContent>(`${GITHUB_API}/browse/${dirName}`, {
      params: { path },
    })
    return response.data
  },
}
