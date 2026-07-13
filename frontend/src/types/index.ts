export interface User {
  id: number
  email: string
  full_name: string
  is_active: boolean
}

export interface ReportListItem {
  id: number
  filename: string
  file_size: number | null
  upload_status: string
  created_at: string
  service_org_name: string | null
  auditor_opinion: string | null
  report_type: string | null
  coverage_start: string | null
  coverage_end: string | null
  analysis_status: string | null
}

export interface AnalysisStatus {
  status: string
  progress_pct: number
  current_step: string
  error_message: string | null
}

export interface ControlItem {
  control_id: string
  description: string
  category: string
  result: string
  test_description: string | null
  exception_detail: string | null
}

export interface ExceptionItem {
  control_id: string
  description: string
  severity: string
  management_response: string | null
}

export interface CUECItem {
  description: string
  category: string
}

export interface SubserviceOrg {
  name: string
  services_provided: string
  method: string
}

export interface RiskArea {
  area: string
  severity: string
  description: string
}

export interface Analysis {
  id: number
  report_id: number
  status: string
  report_type: string | null
  coverage_start: string | null
  coverage_end: string | null
  service_org_name: string | null
  auditor_firm_name: string | null
  auditor_opinion: string | null
  opinion_detail: string | null
  trust_service_criteria: string[] | null
  controls_tested: ControlItem[] | null
  exceptions_noted: ExceptionItem[] | null
  cuecs: CUECItem[] | null
  subservice_orgs: SubserviceOrg[] | null
  risk_areas: RiskArea[] | null
  key_findings_summary: string | null
  ai_model_used: string | null
  processing_time_ms: number | null
  token_count_input: number | null
  token_count_output: number | null
  created_at: string
}
