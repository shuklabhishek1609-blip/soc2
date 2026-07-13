import apiClient from './client'

export const exportApi = {
  excel: async (reportId: number, orgName: string) => {
    const res = await apiClient.get(`/export/${reportId}/excel`, {
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${orgName}_SOC2_Analysis.xlsx`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },

  csv: async (reportId: number, orgName: string) => {
    const res = await apiClient.get(`/export/${reportId}/csv`, {
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${orgName}_Controls.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}
