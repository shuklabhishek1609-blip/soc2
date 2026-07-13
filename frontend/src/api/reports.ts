import apiClient from './client'
import type { ReportListItem } from '../types'

export const reportsApi = {
  upload: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return apiClient.post<{ report_id: number; filename: string }>(
      '/reports/',
      form,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    )
  },

  list: () => apiClient.get<ReportListItem[]>('/reports/'),

  get: (id: number) => apiClient.get(`/reports/${id}`),

  delete: (id: number) => apiClient.delete(`/reports/${id}`),
}
