import json
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.report import Report
from app.models.analysis import Analysis
from app.services.pdf_service import PDFService
from app.services.ai_service import AIService
from app.config import settings

pdf_service = PDFService()
ai_service = AIService()


async def run_analysis(report_id: int):
    """
    Full analysis pipeline. Runs as a FastAPI BackgroundTask.
    Creates its own DB session since background tasks don't share the request session.
    """
    from app.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        try:
            # Load report
            report_result = await db.execute(select(Report).where(Report.id == report_id))
            report = report_result.scalar_one_or_none()
            if not report:
                return

            # Load analysis row
            analysis_result = await db.execute(
                select(Analysis).where(Analysis.report_id == report_id)
            )
            analysis = analysis_result.scalar_one_or_none()
            if not analysis:
                return

            # Update status to running
            analysis.status = "running"
            analysis.progress_pct = 5
            analysis.current_step = "Reading PDF..."
            report.upload_status = "processing"
            await db.commit()

            # PDF extraction
            file_path = str(Path(settings.UPLOAD_DIR) / report.stored_filename)
            extraction = pdf_service.extract_text(file_path)
            report.page_count = extraction.page_count

            analysis.progress_pct = 20
            analysis.current_step = "Preparing document for analysis..."
            await db.commit()

            controls_chunk, metadata_chunk = pdf_service.chunk_for_claude(extraction)

            async def progress_callback(pct: int, step: str):
                analysis.progress_pct = pct
                analysis.current_step = step
                await db.commit()

            # AI extraction
            result = await ai_service.extract_soc2_data(
                controls_chunk, metadata_chunk, progress_callback
            )

            # Persist results
            meta = result.pop("_meta", {})
            analysis.report_type = result.get("report_type")
            analysis.coverage_start = result.get("coverage_start")
            analysis.coverage_end = result.get("coverage_end")
            analysis.service_org_name = result.get("service_org_name")
            analysis.auditor_firm_name = result.get("auditor_firm_name")
            analysis.auditor_opinion = result.get("auditor_opinion")
            analysis.opinion_detail = result.get("opinion_detail")
            analysis.key_findings_summary = result.get("key_findings_summary")

            analysis.trust_service_criteria = json.dumps(result.get("trust_service_criteria") or [])
            analysis.controls_tested = json.dumps(result.get("controls_tested") or [])
            analysis.exceptions_noted = json.dumps(result.get("exceptions_noted") or [])
            analysis.cuecs = json.dumps(result.get("cuecs") or [])
            analysis.subservice_orgs = json.dumps(result.get("subservice_orgs") or [])
            analysis.risk_areas = json.dumps(result.get("risk_areas") or [])

            analysis.ai_model_used = meta.get("ai_model_used")
            analysis.processing_time_ms = meta.get("processing_time_ms")
            analysis.token_count_input = meta.get("token_count_input")
            analysis.token_count_output = meta.get("token_count_output")

            analysis.status = "completed"
            analysis.progress_pct = 100
            analysis.current_step = "Analysis complete"
            report.upload_status = "completed"
            await db.commit()

        except Exception as e:
            await db.rollback()
            async with AsyncSessionLocal() as error_db:
                err_analysis = await error_db.execute(
                    select(Analysis).where(Analysis.report_id == report_id)
                )
                err_analysis = err_analysis.scalar_one_or_none()
                err_report = await error_db.execute(
                    select(Report).where(Report.id == report_id)
                )
                err_report = err_report.scalar_one_or_none()
                if err_analysis:
                    err_analysis.status = "failed"
                    err_analysis.error_message = str(e)
                    err_analysis.current_step = "Analysis failed"
                if err_report:
                    err_report.upload_status = "failed"
                await error_db.commit()
