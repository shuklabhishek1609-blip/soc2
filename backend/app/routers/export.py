from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.report import Report
from app.models.analysis import Analysis
from app.models.user import User
from app.dependencies import get_current_user
from app.services.export_service import export_service

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/{report_id}/excel")
async def export_excel(
    report_id: int,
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
    if not analysis or analysis.status != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")

    excel_bytes = export_service.build_excel(analysis)
    org_name = (analysis.service_org_name or "SOC2").replace(" ", "_")
    filename = f"{org_name}_SOC2_Analysis.xlsx"

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{report_id}/csv")
async def export_csv(
    report_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import csv
    import io
    import json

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
    if not analysis or analysis.status != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")

    controls = json.loads(analysis.controls_tested or "[]")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Control ID", "Category", "Description", "Test Procedure", "Result", "Exception Detail"])
    for c in controls:
        writer.writerow([
            c.get("control_id", ""),
            c.get("category", ""),
            c.get("description", ""),
            c.get("test_description", ""),
            c.get("result", ""),
            c.get("exception_detail", "") or "",
        ])

    org_name = (analysis.service_org_name or "SOC2").replace(" ", "_")
    filename = f"{org_name}_Controls.csv"

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
