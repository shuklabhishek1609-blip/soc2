import json
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.report import Report
from app.models.analysis import Analysis
from app.models.user import User
from app.schemas.analysis import AnalysisStatusOut, AnalysisOut
from app.dependencies import get_current_user
from app.services import analysis_service

router = APIRouter(prefix="/analysis", tags=["analysis"])


def _parse_json_field(value):
    if value is None:
        return []
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return []
    return value


@router.get("/{report_id}/status", response_model=AnalysisStatusOut)
async def get_analysis_status(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify ownership
    report_result = await db.execute(
        select(Report).where(Report.id == report_id, Report.user_id == current_user.id)
    )
    if not report_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Report not found")

    analysis_result = await db.execute(
        select(Analysis).where(Analysis.report_id == report_id)
    )
    analysis = analysis_result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return AnalysisStatusOut(
        status=analysis.status,
        progress_pct=analysis.progress_pct or 0,
        current_step=analysis.current_step or "Queued",
        error_message=analysis.error_message,
    )


@router.get("/{report_id}", response_model=AnalysisOut)
async def get_analysis(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report_result = await db.execute(
        select(Report).where(Report.id == report_id, Report.user_id == current_user.id)
    )
    if not report_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Report not found")

    analysis_result = await db.execute(
        select(Analysis).where(Analysis.report_id == report_id)
    )
    analysis = analysis_result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return AnalysisOut(
        id=analysis.id,
        report_id=analysis.report_id,
        status=analysis.status,
        report_type=analysis.report_type,
        coverage_start=analysis.coverage_start,
        coverage_end=analysis.coverage_end,
        service_org_name=analysis.service_org_name,
        auditor_firm_name=analysis.auditor_firm_name,
        auditor_opinion=analysis.auditor_opinion,
        opinion_detail=analysis.opinion_detail,
        key_findings_summary=analysis.key_findings_summary,
        ai_model_used=analysis.ai_model_used,
        processing_time_ms=analysis.processing_time_ms,
        token_count_input=analysis.token_count_input,
        token_count_output=analysis.token_count_output,
        trust_service_criteria=_parse_json_field(analysis.trust_service_criteria),
        controls_tested=_parse_json_field(analysis.controls_tested),
        exceptions_noted=_parse_json_field(analysis.exceptions_noted),
        cuecs=_parse_json_field(analysis.cuecs),
        subservice_orgs=_parse_json_field(analysis.subservice_orgs),
        risk_areas=_parse_json_field(analysis.risk_areas),
        created_at=analysis.created_at,
    )


@router.post("/{report_id}/retry")
async def retry_analysis(
    report_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report_result = await db.execute(
        select(Report).where(Report.id == report_id, Report.user_id == current_user.id)
    )
    report = report_result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    analysis_result = await db.execute(
        select(Analysis).where(Analysis.report_id == report_id)
    )
    analysis = analysis_result.scalar_one_or_none()
    if analysis:
        analysis.status = "pending"
        analysis.progress_pct = 0
        analysis.error_message = None
        analysis.current_step = "Queued"
    else:
        analysis = Analysis(report_id=report_id)
        db.add(analysis)

    report.upload_status = "pending"
    await db.commit()

    background_tasks.add_task(analysis_service.run_analysis, report_id)
    return {"message": "Analysis re-queued"}
