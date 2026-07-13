import apiClient from './client'
import type { Analysis, AnalysisStatus } from '../types'

export const analysisApi = {
  getStatus: (reportId: number) =>
    apiClient.get<AnalysisStatus>(`/analysis/${reportId}/status`),

  get: (reportId: number) =>
    apiClient.get<Analysis>(`/analysis/${reportId}`),

  retry: (reportId: number) =>
    apiClient.post(`/analysis/${reportId}/retry`),
}
