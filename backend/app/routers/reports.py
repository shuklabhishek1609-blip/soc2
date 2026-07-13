import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from app.database import get_db
from app.models.report import Report
from app.models.analysis import Analysis
from app.models.user import User
from app.schemas.report import ReportOut, ReportListOut
from app.dependencies import get_current_user
from app.config import settings
from app.services import analysis_service

router = APIRouter(prefix="/reports", tags=["reports"])

MAX_SIZE = settings.MAX_PDF_SIZE_MB * 1024 * 1024


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
async def upload_report(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    # Read file
    content = await file.read()

    # Validate magic bytes
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="File is not a valid PDF")

    # Validate size
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {settings.MAX_PDF_SIZE_MB}MB",
        )

    # Save to disk
    stored_filename = f"{uuid.uuid4()}.pdf"
    file_path = Path(settings.UPLOAD_DIR) / stored_filename
    file_path.write_bytes(content)

    # Create DB records
    report = Report(
        user_id=current_user.id,
        filename=file.filename,
        stored_filename=stored_filename,
        file_size=len(content),
        upload_status="pending",
    )
    db.add(report)
    await db.flush()  # get report.id

    analysis = Analysis(report_id=report.id)
    db.add(analysis)
    await db.commit()
    await db.refresh(report)

    # Queue background analysis
    background_tasks.add_task(analysis_service.run_analysis, report.id)

    return {"report_id": report.id, "filename": file.filename, "message": "Analysis started"}


@router.get("/", response_model=List[ReportListOut])
async def list_reports(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Report, Analysis)
        .outerjoin(Analysis, Report.id == Analysis.report_id)
        .where(Report.user_id == current_user.id)
        .order_by(Report.created_at.desc())
    )
    rows = result.all()

    reports_out = []
    for report, analysis in rows:
        reports_out.append(
            ReportListOut(
                id=report.id,
                filename=report.filename,
                file_size=report.file_size,
                upload_status=report.upload_status,
                created_at=report.created_at,
                service_org_name=analysis.service_org_name if analysis else None,
                auditor_opinion=analysis.auditor_opinion if analysis else None,
                report_type=analysis.report_type if analysis else None,
                coverage_start=analysis.coverage_start if analysis else None,
                coverage_end=analysis.coverage_end if analysis else None,
                analysis_status=analysis.status if analysis else None,
            )
        )
    return reports_out


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Report).where(Report.id == report_id, Report.user_id == current_user.id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Report).where(Report.id == report_id, Report.user_id == current_user.id)
    )
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Delete file from disk
    file_path = Path(settings.UPLOAD_DIR) / report.stored_filename
    if file_path.exists():
        file_path.unlink()

    await db.delete(report)
    await db.commit()
