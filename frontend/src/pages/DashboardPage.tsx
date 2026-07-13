import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { reportsApi } from '../api/reports'
import { format } from 'date-fns'
import { Upload, FileText, Trash2, ChevronRight, AlertCircle } from 'lucide-react'
import type { ReportListItem } from '../types'

function OpinionBadge({ opinion }: { opinion: string | null }) {
  if (!opinion) return <span className="text-gray-400 text-xs">Pending</span>
  const isClean = opinion.toLowerCase().includes('unqualified')
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
        isClean ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
      }`}
    >
      {opinion}
    </span>
  )
}

function StatusBadge({ status }: { status: string | null }) {
  const map: Record<string, string> = {
    completed: 'bg-green-100 text-green-700',
    running: 'bg-blue-100 text-blue-700',
    pending: 'bg-yellow-100 text-yellow-700',
    failed: 'bg-red-100 text-red-700',
  }
  const s = status || 'pending'
  return (
    <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium ${map[s] || 'bg-gray-100 text-gray-600'}`}>
      {s}
    </span>
  )
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { data: reports = [], isLoading } = useQuery({
    queryKey: ['reports'],
    queryFn: () => reportsApi.list().then((r) => r.data),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => reportsApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['reports'] }),
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
      </div>
    )
  }

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">SOC2 Reports</h1>
          <p className="text-gray-500 text-sm mt-1">{reports.length} report{reports.length !== 1 ? 's' : ''} analyzed</p>
        </div>
        <button
          onClick={() => navigate('/upload')}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-[#0d1f3c] text-white rounded-lg text-sm font-medium hover:bg-[#1e3a6e] transition-colors"
        >
          <Upload size={16} />
          Upload Report
        </button>
      </div>

      {reports.length === 0 ? (
        <div className="text-center py-20 bg-white rounded-2xl border border-gray-200">
          <FileText className="mx-auto text-gray-300 mb-3" size={48} />
          <h3 className="text-gray-600 font-medium mb-1">No reports yet</h3>
          <p className="text-gray-400 text-sm mb-4">Upload your first SOC2 PDF to get started</p>
          <button
            onClick={() => navigate('/upload')}
            className="inline-flex items-center gap-2 px-4 py-2 bg-[#0d1f3c] text-white rounded-lg text-sm font-medium hover:bg-[#1e3a6e] transition-colors"
          >
            <Upload size={15} /> Upload Now
          </button>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-100 bg-gray-50">
                <th className="text-left px-6 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Organization</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Report Type</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Period</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Opinion</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Status</th>
                <th className="text-left px-4 py-3 text-xs font-semibold text-gray-500 uppercase tracking-wider">Uploaded</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {reports.map((report: ReportListItem) => (
                <tr
                  key={report.id}
                  onClick={() => report.analysis_status === 'completed' && navigate(`/reports/${report.id}`)}
                  className={`group transition-colors ${report.analysis_status === 'completed' ? 'hover:bg-blue-50 cursor-pointer' : ''}`}
                >
                  <td className="px-6 py-4">
                    <div className="font-medium text-gray-900">{report.service_org_name || '—'}</div>
                    <div className="text-xs text-gray-400 mt-0.5 truncate max-w-[200px]">{report.filename}</div>
                  </td>
                  <td className="px-4 py-4 text-sm text-gray-600">{report.report_type || '—'}</td>
                  <td className="px-4 py-4 text-sm text-gray-600">
                    {report.coverage_start && report.coverage_end
                      ? `${report.coverage_start} → ${report.coverage_end}`
                      : '—'}
                  </td>
                  <td className="px-4 py-4"><OpinionBadge opinion={report.auditor_opinion} /></td>
                  <td className="px-4 py-4"><StatusBadge status={report.analysis_status} /></td>
                  <td className="px-4 py-4 text-sm text-gray-500">
                    {format(new Date(report.created_at), 'MMM d, yyyy')}
                  </td>
                  <td className="px-4 py-4">
                    <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      {report.analysis_status === 'completed' && (
                        <ChevronRight size={16} className="text-blue-500" />
                      )}
                      <button
                        onClick={(e) => { e.stopPropagation(); deleteMutation.mutate(report.id) }}
                        className="p-1 text-gray-400 hover:text-red-500 transition-colors"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
