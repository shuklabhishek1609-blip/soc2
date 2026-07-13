from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ReportOut(BaseModel):
    id: int
    filename: str
    file_size: Optional[int]
    page_count: Optional[int]
    upload_status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ReportListOut(BaseModel):
    id: int
    filename: str
    file_size: Optional[int]
    upload_status: str
    created_at: datetime
    service_org_name: Optional[str] = None
    auditor_opinion: Optional[str] = None
    report_type: Optional[str] = None
    coverage_start: Optional[str] = None
    coverage_end: Optional[str] = None
    analysis_status: Optional[str] = None

    class Config:
        from_attributes = True
