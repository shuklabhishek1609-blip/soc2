import apiClient from './client'
import type { User } from '../types'

export const authApi = {
  register: (data: { email: string; full_name: string; password: string }) =>
    apiClient.post<User>('/auth/register', data),

  login: (data: { email: string; password: string }) =>
    apiClient.post<{ access_token: string; refresh_token: string }>('/auth/login', data),

  me: () => apiClient.get<User>('/auth/me'),
}
