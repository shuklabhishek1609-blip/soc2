from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("reports.id", ondelete="CASCADE"), unique=True, nullable=False)
    status = Column(String, default="pending")  # pending|running|completed|failed
    progress_pct = Column(Integer, default=0)
    current_step = Column(String, default="Queued")
    error_message = Column(Text)

    # Extracted fields
    report_type = Column(String)           # Type I | Type II
    coverage_start = Column(String)        # ISO date string
    coverage_end = Column(String)
    service_org_name = Column(String)
    auditor_firm_name = Column(String)
    auditor_opinion = Column(String)       # Unqualified | Qualified | Adverse | Disclaimer
    opinion_detail = Column(Text)

    # JSON columns stored as Text
    trust_service_criteria = Column(Text)  # JSON list
    controls_tested = Column(Text)         # JSON list
    exceptions_noted = Column(Text)        # JSON list
    cuecs = Column(Text)                   # JSON list
    subservice_orgs = Column(Text)         # JSON list
    risk_areas = Column(Text)              # JSON list
    key_findings_summary = Column(Text)

    # Metadata
    ai_model_used = Column(String)
    processing_time_ms = Column(Integer)
    token_count_input = Column(Integer)
    token_count_output = Column(Integer)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    report = relationship("Report", back_populates="analysis")
