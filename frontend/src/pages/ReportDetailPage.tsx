import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { analysisApi } from '../api/analysis'
import { exportApi } from '../api/export'
import {
  Download, RefreshCw, ArrowLeft, CheckCircle, XCircle,
  AlertTriangle, Shield, Users, Building2, FileWarning, BarChart3
} from 'lucide-react'
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar,
  ResponsiveContainer, Tooltip
} from 'recharts'
import type { Analysis, ControlItem, ExceptionItem } from '../types'

// ── Small helpers ────────────────────────────────────────────────────────────

function OpinionBadge({ opinion }: { opinion: string | null }) {
  if (!opinion) return null
  const clean = opinion.toLowerCase().includes('unqualified')
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-semibold ${clean ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
      {clean ? <CheckCircle size={14} /> : <XCircle size={14} />}
      {opinion}
    </span>
  )
}

function SeverityBadge({ severity }: { severity: string }) {
  const map: Record<string, string> = {
    High: 'bg-red-100 text-red-700',
    Medium: 'bg-orange-100 text-orange-700',
    Low: 'bg-yellow-100 text-yellow-700',
    Informational: 'bg-gray-100 text-gray-600',
  }
  return (
    <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium ${map[severity] || 'bg-gray-100 text-gray-600'}`}>
      {severity}
    </span>
  )
}

function ResultBadge({ result }: { result: string }) {
  if (result === 'No Exception Noted') return <span className="inline-flex items-center gap-1 text-green-600 text-xs font-medium"><CheckCircle size={12} />Pass</span>
  if (result === 'Exception Noted') return <span className="inline-flex items-center gap-1 text-red-600 text-xs font-medium"><XCircle size={12} />Exception</span>
  return <span className="text-gray-400 text-xs">{result}</span>
}

// ── Progress screen ──────────────────────────────────────────────────────────

function AnalysisProgress({ reportId }: { reportId: number }) {
  const qc = useQueryClient()
  const { data, isError } = useQuery({
    queryKey: ['analysis-status', reportId],
    queryFn: () => analysisApi.getStatus(reportId).then((r) => r.data),
    refetchInterval: (data) =>
      data?.state?.data?.status === 'completed' || data?.state?.data?.status === 'failed' ? false : 2000,
  })

  useEffect(() => {
    if (data?.status === 'completed') {
      qc.invalidateQueries({ queryKey: ['analysis', reportId] })
    }
  }, [data?.status])

  const pct = data?.progress_pct ?? 0

  return (
    <div className="flex flex-col items-center justify-center h-full py-24 px-8 max-w-lg mx-auto text-center">
      {data?.status === 'failed' ? (
        <>
          <XCircle className="text-red-500 mb-4" size={48} />
          <h2 className="text-xl font-bold text-gray-800 mb-2">Analysis Failed</h2>
          <p className="text-gray-500 text-sm">{data.error_message || 'An unexpected error occurred.'}</p>
        </>
      ) : (
        <>
          <div className="relative w-24 h-24 mb-6">
            <svg className="w-24 h-24 -rotate-90" viewBox="0 0 96 96">
              <circle cx="48" cy="48" r="40" fill="none" stroke="#e5e7eb" strokeWidth="8" />
              <circle
                cx="48" cy="48" r="40" fill="none"
                stroke="#1e3a6e" strokeWidth="8"
                strokeDasharray={`${2 * Math.PI * 40}`}
                strokeDashoffset={`${2 * Math.PI * 40 * (1 - pct / 100)}`}
                strokeLinecap="round"
                className="transition-all duration-500"
              />
            </svg>
            <span className="absolute inset-0 flex items-center justify-center text-lg font-bold text-gray-800">{pct}%</span>
          </div>
          <h2 className="text-xl font-bold text-gray-800 mb-2">Analyzing Report</h2>
          <p className="text-gray-500 text-sm">{data?.current_step || 'Starting...'}</p>
          <p className="text-gray-400 text-xs mt-3">Claude AI is reading and extracting all compliance data</p>
        </>
      )}
    </div>
  )
}

// ── Main page ────────────────────────────────────────────────────────────────

const TABS = ['Overview', 'Controls', 'Exceptions', 'CUECs & Subservicers', 'Raw Data']

export default function ReportDetailPage() {
  const { id } = useParams<{ id: string }>()
  const reportId = parseInt(id!)
  const navigate = useNavigate()
  const [tab, setTab] = useState('Overview')
  const [controlFilter, setControlFilter] = useState('')
  const [exportingExcel, setExportingExcel] = useState(false)

  const { data: statusData } = useQuery({
    queryKey: ['analysis-status', reportId],
    queryFn: () => analysisApi.getStatus(reportId).then((r) => r.data),
    refetchInterval: (query) => {
      const s = query.state.data?.status
      return s === 'completed' || s === 'failed' ? false : 2000
    },
  })

  const { data: analysis } = useQuery({
    queryKey: ['analysis', reportId],
    queryFn: () => analysisApi.get(reportId).then((r) => r.data),
    enabled: statusData?.status === 'completed',
  })

  if (!statusData || statusData.status === 'pending' || statusData.status === 'running') {
    return <AnalysisProgress reportId={reportId} />
  }

  if (statusData.status === 'failed') {
    return <AnalysisProgress reportId={reportId} />
  }

  if (!analysis) {
    return <div className="flex items-center justify-center h-full"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" /></div>
  }

  const controls = analysis.controls_tested || []
  const exceptions = analysis.exceptions_noted || []
  const cuecs = analysis.cuecs || []
  const subserviceOrgs = analysis.subservice_orgs || []
  const riskAreas = analysis.risk_areas || []
  const tsc = analysis.trust_service_criteria || []

  const exceptionCount = controls.filter((c) => c.result === 'Exception Noted').length
  const passCount = controls.filter((c) => c.result === 'No Exception Noted').length

  const filteredControls = controls.filter((c) =>
    !controlFilter ||
    c.control_id?.toLowerCase().includes(controlFilter.toLowerCase()) ||
    c.description?.toLowerCase().includes(controlFilter.toLowerCase()) ||
    c.category?.toLowerCase().includes(controlFilter.toLowerCase())
  )

  const radarData = riskAreas.map((r) => ({
    area: r.area,
    severity: r.severity === 'High' ? 3 : r.severity === 'Medium' ? 2 : 1,
  }))

  const handleExcelExport = async () => {
    setExportingExcel(true)
    try {
      await exportApi.excel(reportId, analysis.service_org_name || 'SOC2')
    } finally {
      setExportingExcel(false)
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-8 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={() => navigate('/')} className="text-gray-400 hover:text-gray-600 transition-colors">
              <ArrowLeft size={20} />
            </button>
            <div>
              <h1 className="text-lg font-bold text-gray-900">{analysis.service_org_name || 'SOC2 Report'}</h1>
              <p className="text-xs text-gray-400">
                {analysis.report_type} · {analysis.coverage_start} → {analysis.coverage_end} · {analysis.auditor_firm_name}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <OpinionBadge opinion={analysis.auditor_opinion} />
            <button
              onClick={handleExcelExport}
              disabled={exportingExcel}
              className="inline-flex items-center gap-2 px-4 py-2 bg-[#0d1f3c] text-white rounded-lg text-sm font-medium hover:bg-[#1e3a6e] transition-colors disabled:opacity-60"
            >
              <Download size={15} />
              {exportingExcel ? 'Exporting...' : 'Export Excel'}
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 mt-4 -mb-4">
          {TABS.map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                tab === t
                  ? 'border-[#0d1f3c] text-[#0d1f3c]'
                  : 'border-transparent text-gray-500 hover:text-gray-700'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-y-auto p-8">

        {/* ── Overview ── */}
        {tab === 'Overview' && (
          <div className="space-y-6">
            {/* Stats row */}
            <div className="grid grid-cols-4 gap-4">
              {[
                { label: 'Total Controls', value: controls.length, icon: Shield, color: 'text-blue-600 bg-blue-50' },
                { label: 'Passed', value: passCount, icon: CheckCircle, color: 'text-green-600 bg-green-50' },
                { label: 'Exceptions', value: exceptionCount, icon: AlertTriangle, color: 'text-red-600 bg-red-50' },
                { label: 'CUECs', value: cuecs.length, icon: Users, color: 'text-purple-600 bg-purple-50' },
              ].map(({ label, value, icon: Icon, color }) => (
                <div key={label} className="bg-white rounded-xl border border-gray-200 p-4 flex items-center gap-4">
                  <div className={`p-2.5 rounded-lg ${color}`}><Icon size={20} /></div>
                  <div>
                    <p className="text-2xl font-bold text-gray-900">{value}</p>
                    <p className="text-xs text-gray-500">{label}</p>
                  </div>
                </div>
              ))}
            </div>

            {/* TSC coverage */}
            <div className="bg-white rounded-xl border border-gray-200 p-5">
              <h3 className="font-semibold text-gray-800 mb-3">Trust Service Criteria Coverage</h3>
              <div className="flex flex-wrap gap-2">
                {['Security', 'Availability', 'Processing Integrity', 'Confidentiality', 'Privacy'].map((c) => {
                  const covered = tsc.includes(c)
                  return (
                    <span
                      key={c}
                      className={`px-3 py-1.5 rounded-lg text-sm font-medium border ${
                        covered
                          ? 'bg-green-50 border-green-200 text-green-800'
                          : 'bg-gray-50 border-gray-200 text-gray-400'
                      }`}
                    >
                      {covered ? '✓' : '○'} {c}
                    </span>
                  )
                })}
              </div>
            </div>

            {/* Findings summary */}
            {analysis.key_findings_summary && (
              <div className="bg-white rounded-xl border border-gray-200 p-5">
                <h3 className="font-semibold text-gray-800 mb-2">Key Findings Summary</h3>
                <p className="text-gray-600 text-sm leading-relaxed">{analysis.key_findings_summary}</p>
              </div>
            )}

            {/* Opinion detail */}
            {analysis.opinion_detail && (
              <div className="bg-white rounded-xl border border-gray-200 p-5">
                <h3 className="font-semibold text-gray-800 mb-2">Auditor Opinion</h3>
                <p className="text-gray-600 text-sm leading-relaxed italic">{analysis.opinion_detail}</p>
              </div>
            )}

            {/* Risk radar */}
            {radarData.length > 0 && (
              <div className="bg-white rounded-xl border border-gray-200 p-5">
                <h3 className="font-semibold text-gray-800 mb-4">Risk Profile</h3>
                <ResponsiveContainer width="100%" height={280}>
                  <RadarChart data={radarData}>
                    <PolarGrid />
                    <PolarAngleAxis dataKey="area" tick={{ fontSize: 11 }} />
                    <Radar name="Severity" dataKey="severity" stroke="#1e3a6e" fill="#1e3a6e" fillOpacity={0.3} />
                    <Tooltip />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}

        {/* ── Controls ── */}
        {tab === 'Controls' && (
          <div>
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm text-gray-500">{filteredControls.length} of {controls.length} controls</p>
              <input
                type="text"
                placeholder="Filter by ID, category, description..."
                value={controlFilter}
                onChange={(e) => setControlFilter(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm w-72 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-100 bg-gray-50">
                    <th className="text-left px-4 py-3 font-semibold text-gray-600 text-xs uppercase w-24">Control ID</th>
                    <th className="text-left px-4 py-3 font-semibold text-gray-600 text-xs uppercase w-32">Category</th>
                    <th className="text-left px-4 py-3 font-semibold text-gray-600 text-xs uppercase">Description</th>
                    <th className="text-left px-4 py-3 font-semibold text-gray-600 text-xs uppercase w-28">Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {filteredControls.map((control, i) => (
                    <tr key={i} className={control.result === 'Exception Noted' ? 'bg-red-50' : 'hover:bg-gray-50'}>
                      <td className="px-4 py-3 font-mono text-xs font-medium text-gray-700">{control.control_id}</td>
                      <td className="px-4 py-3 text-xs text-gray-500">{control.category}</td>
                      <td className="px-4 py-3 text-xs text-gray-700">
                        <div>{control.description}</div>
                        {control.exception_detail && (
                          <div className="mt-1 text-red-600 italic">{control.exception_detail}</div>
                        )}
                      </td>
                      <td className="px-4 py-3"><ResultBadge result={control.result} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ── Exceptions ── */}
        {tab === 'Exceptions' && (
          <div>
            {exceptions.length === 0 ? (
              <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
                <CheckCircle className="mx-auto text-green-400 mb-3" size={40} />
                <p className="font-semibold text-green-700">No exceptions noted</p>
                <p className="text-sm text-gray-400 mt-1">This is a clean report with no deviations found.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {exceptions.map((exc, i) => (
                  <div key={i} className="bg-white rounded-xl border border-gray-200 p-5">
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-gray-500 bg-gray-100 px-2 py-0.5 rounded">{exc.control_id}</span>
                        <SeverityBadge severity={exc.severity} />
                      </div>
                    </div>
                    <p className="text-sm text-gray-700 mb-2">{exc.description}</p>
                    {exc.management_response && (
                      <div className="mt-2 p-3 bg-blue-50 rounded-lg">
                        <p className="text-xs font-semibold text-blue-700 mb-1">Management Response</p>
                        <p className="text-xs text-blue-600">{exc.management_response}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ── CUECs & Subservicers ── */}
        {tab === 'CUECs & Subservicers' && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 p-5">
              <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2">
                <Users size={18} className="text-purple-500" /> Complementary User Entity Controls ({cuecs.length})
              </h3>
              {cuecs.length === 0 ? (
                <p className="text-gray-400 text-sm">None identified.</p>
              ) : (
                <div className="space-y-2">
                  {cuecs.map((c, i) => (
                    <div key={i} className="flex gap-3 p-3 bg-gray-50 rounded-lg">
                      <span className="text-xs font-medium text-purple-600 bg-purple-50 px-2 py-0.5 rounded h-fit shrink-0">{c.category}</span>
                      <p className="text-sm text-gray-700">{c.description}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white rounded-xl border border-gray-200 p-5">
              <h3 className="font-semibold text-gray-800 mb-4 flex items-center gap-2">
                <Building2 size={18} className="text-orange-500" /> Subservice Organizations ({subserviceOrgs.length})
              </h3>
              {subserviceOrgs.length === 0 ? (
                <p className="text-gray-400 text-sm">None identified.</p>
              ) : (
                <div className="space-y-3">
                  {subserviceOrgs.map((o, i) => (
                    <div key={i} className="p-4 border border-gray-200 rounded-lg">
                      <div className="flex items-center justify-between mb-1">
                        <p className="font-semibold text-gray-800">{o.name}</p>
                        <span className="text-xs font-medium px-2 py-0.5 bg-gray-100 text-gray-600 rounded">{o.method}</span>
                      </div>
                      <p className="text-sm text-gray-500">{o.services_provided}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* ── Raw Data ── */}
        {tab === 'Raw Data' && (
          <div className="bg-white rounded-xl border border-gray-200 p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-gray-800">Raw Extracted JSON</h3>
              <div className="text-xs text-gray-400">
                {analysis.token_count_input?.toLocaleString()} input tokens · {analysis.token_count_output?.toLocaleString()} output tokens · {((analysis.processing_time_ms || 0) / 1000).toFixed(1)}s
              </div>
            </div>
            <pre className="text-xs text-gray-600 overflow-auto max-h-[600px] bg-gray-50 p-4 rounded-lg">
              {JSON.stringify(analysis, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  )
}
