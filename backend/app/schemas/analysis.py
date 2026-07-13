from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class AnalysisStatusOut(BaseModel):
    status: str
    progress_pct: int
    current_step: str
    error_message: Optional[str] = None


class ControlItem(BaseModel):
    control_id: str
    description: str
    category: str
    result: str
    test_description: Optional[str] = None
    exception_detail: Optional[str] = None


class ExceptionItem(BaseModel):
    control_id: str
    description: str
    severity: str
    management_response: Optional[str] = None


class CUECItem(BaseModel):
    description: str
    category: str


class SubserviceOrg(BaseModel):
    name: str
    services_provided: str
    method: str


class RiskArea(BaseModel):
    area: str
    severity: str
    description: str


class AnalysisOut(BaseModel):
    id: int
    report_id: int
    status: str
    report_type: Optional[str]
    coverage_start: Optional[str]
    coverage_end: Optional[str]
    service_org_name: Optional[str]
    auditor_firm_name: Optional[str]
    auditor_opinion: Optional[str]
    opinion_detail: Optional[str]
    trust_service_criteria: Optional[List[str]]
    controls_tested: Optional[List[Any]]
    exceptions_noted: Optional[List[Any]]
    cuecs: Optional[List[Any]]
    subservice_orgs: Optional[List[Any]]
    risk_areas: Optional[List[Any]]
    key_findings_summary: Optional[str]
    ai_model_used: Optional[str]
    processing_time_ms: Optional[int]
    token_count_input: Optional[int]
    token_count_output: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True
