import io
import json
from typing import List, Any
import openpyxl
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, NamedStyle
)
from openpyxl.utils import get_column_letter
from openpyxl.chart import BarChart, Reference
from app.models.analysis import Analysis

# Colors
NAVY = "00203864"
WHITE = "FFFFFFFF"
RED_LIGHT = "FFCCCC"
ORANGE_LIGHT = "FFE5CC"
YELLOW_LIGHT = "FFFFCC"
GREEN_LIGHT = "CCFFCC"
GRAY_LIGHT = "F5F5F5"
RED_DARK = "CC0000"
ORANGE_DARK = "FF6600"
GREEN_DARK = "006600"


def _header_font():
    return Font(name="Calibri", bold=True, color=WHITE, size=11)


def _body_font():
    return Font(name="Calibri", size=10)


def _header_fill():
    return PatternFill(start_color=NAVY, end_color=NAVY, fill_type="solid")


def _thin_border():
    side = Side(style="thin", color="CCCCCC")
    return Border(left=side, right=side, top=side, bottom=side)


def _style_header_row(ws, row_num: int, num_cols: int):
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row_num, column=col)
        cell.font = _header_font()
        cell.fill = _header_fill()
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell.border = _thin_border()


def _auto_width(ws, min_width=10, max_width=60):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, min_width), max_width)


class ExportService:
    def build_excel(self, analysis: Analysis) -> bytes:
        wb = openpyxl.Workbook()

        self._build_executive_summary(wb, analysis)
        self._build_controls_sheet(wb, analysis)
        self._build_exceptions_sheet(wb, analysis)
        self._build_cuecs_sheet(wb, analysis)
        self._build_subservice_sheet(wb, analysis)
        self._build_risk_sheet(wb, analysis)

        # Remove default sheet
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    # ── Sheet 1: Executive Summary ─────────────────────────────────────────
    def _build_executive_summary(self, wb, analysis: Analysis):
        ws = wb.create_sheet("Executive Summary")
        ws.sheet_view.showGridLines = False

        tsc = json.loads(analysis.trust_service_criteria or "[]")
        controls = json.loads(analysis.controls_tested or "[]")
        exceptions = json.loads(analysis.exceptions_noted or "[]")

        exception_count = len(exceptions)
        total_controls = len(controls)
        clean_controls = sum(1 for c in controls if c.get("result") == "No Exception Noted")

        rows = [
            ("SOC2 ANALYSIS REPORT", None),
            ("", None),
            ("Organization", analysis.service_org_name or "N/A"),
            ("Auditor Firm", analysis.auditor_firm_name or "N/A"),
            ("Report Type", analysis.report_type or "N/A"),
            ("Audit Period Start", analysis.coverage_start or "N/A"),
            ("Audit Period End", analysis.coverage_end or "N/A"),
            ("Auditor Opinion", analysis.auditor_opinion or "N/A"),
            ("", None),
            ("Trust Service Criteria Covered", ", ".join(tsc) if tsc else "N/A"),
            ("", None),
            ("CONTROLS SUMMARY", None),
            ("Total Controls Tested", str(total_controls)),
            ("Controls Passed", str(clean_controls)),
            ("Exceptions Noted", str(exception_count)),
            ("", None),
            ("AUDITOR OPINION DETAIL", None),
            ("", analysis.opinion_detail or "N/A"),
            ("", None),
            ("KEY FINDINGS SUMMARY", None),
            ("", analysis.key_findings_summary or "N/A"),
        ]

        for i, (label, value) in enumerate(rows, start=1):
            ws.cell(row=i, column=1, value=label)
            if value is not None:
                ws.cell(row=i, column=2, value=value)

            label_cell = ws.cell(row=i, column=1)
            if label in ("SOC2 ANALYSIS REPORT", "CONTROLS SUMMARY", "KEY FINDINGS SUMMARY", "AUDITOR OPINION DETAIL"):
                label_cell.font = Font(name="Calibri", bold=True, size=13, color=NAVY)
            elif label:
                label_cell.font = Font(name="Calibri", bold=True, size=10)
            else:
                label_cell.font = _body_font()

            val_cell = ws.cell(row=i, column=2)
            val_cell.font = _body_font()
            val_cell.alignment = Alignment(wrap_text=True)

            # Opinion coloring
            if label == "Auditor Opinion" and value:
                if "Unqualified" in value:
                    val_cell.font = Font(name="Calibri", bold=True, color=GREEN_DARK, size=10)
                else:
                    val_cell.font = Font(name="Calibri", bold=True, color=RED_DARK, size=10)

        ws.column_dimensions["A"].width = 32
        ws.column_dimensions["B"].width = 70
        ws.row_dimensions[1].height = 30

    # ── Sheet 2: Controls Matrix ───────────────────────────────────────────
    def _build_controls_sheet(self, wb, analysis: Analysis):
        ws = wb.create_sheet("Controls Matrix")
        controls = json.loads(analysis.controls_tested or "[]")

        headers = ["Control ID", "Category", "Description", "Test Procedure", "Result", "Exception Detail"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        _style_header_row(ws, 1, len(headers))
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"

        for row_idx, control in enumerate(controls, start=2):
            values = [
                control.get("control_id", ""),
                control.get("category", ""),
                control.get("description", ""),
                control.get("test_description", ""),
                control.get("result", ""),
                control.get("exception_detail", "") or "",
            ]
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col, value=val)
                cell.font = _body_font()
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = _thin_border()

            # Highlight exception rows red
            if control.get("result") == "Exception Noted":
                for col in range(1, len(headers) + 1):
                    ws.cell(row=row_idx, column=col).fill = PatternFill(
                        start_color=RED_LIGHT, end_color=RED_LIGHT, fill_type="solid"
                    )

        ws.column_dimensions["A"].width = 14
        ws.column_dimensions["B"].width = 22
        ws.column_dimensions["C"].width = 50
        ws.column_dimensions["D"].width = 45
        ws.column_dimensions["E"].width = 22
        ws.column_dimensions["F"].width = 45

    # ── Sheet 3: Exceptions Log ────────────────────────────────────────────
    def _build_exceptions_sheet(self, wb, analysis: Analysis):
        ws = wb.create_sheet("Exceptions Log")
        exceptions = json.loads(analysis.exceptions_noted or "[]")

        headers = ["Control ID", "Description", "Severity", "Management Response"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        _style_header_row(ws, 1, len(headers))
        ws.freeze_panes = "A2"

        severity_colors = {
            "High": RED_LIGHT,
            "Medium": ORANGE_LIGHT,
            "Low": YELLOW_LIGHT,
            "Informational": GRAY_LIGHT,
        }

        for row_idx, exc in enumerate(exceptions, start=2):
            severity = exc.get("severity", "Low")
            values = [
                exc.get("control_id", ""),
                exc.get("description", ""),
                severity,
                exc.get("management_response", "") or "",
            ]
            fill_color = severity_colors.get(severity, GRAY_LIGHT)
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col, value=val)
                cell.font = _body_font()
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = _thin_border()
                cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

        ws.column_dimensions["A"].width = 14
        ws.column_dimensions["B"].width = 55
        ws.column_dimensions["C"].width = 16
        ws.column_dimensions["D"].width = 55

        if not exceptions:
            ws.cell(row=2, column=1, value="No exceptions noted — clean report.")
            ws.cell(row=2, column=1).font = Font(name="Calibri", bold=True, color=GREEN_DARK)

    # ── Sheet 4: CUECs ─────────────────────────────────────────────────────
    def _build_cuecs_sheet(self, wb, analysis: Analysis):
        ws = wb.create_sheet("CUECs")
        cuecs = json.loads(analysis.cuecs or "[]")

        headers = ["#", "Category", "Description"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        _style_header_row(ws, 1, len(headers))

        for row_idx, cuec in enumerate(cuecs, start=2):
            values = [row_idx - 1, cuec.get("category", ""), cuec.get("description", "")]
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col, value=val)
                cell.font = _body_font()
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = _thin_border()
                if row_idx % 2 == 0:
                    cell.fill = PatternFill(start_color=GRAY_LIGHT, end_color=GRAY_LIGHT, fill_type="solid")

        ws.column_dimensions["A"].width = 6
        ws.column_dimensions["B"].width = 25
        ws.column_dimensions["C"].width = 80

    # ── Sheet 5: Subservice Organizations ──────────────────────────────────
    def _build_subservice_sheet(self, wb, analysis: Analysis):
        ws = wb.create_sheet("Subservice Orgs")
        orgs = json.loads(analysis.subservice_orgs or "[]")

        headers = ["Organization Name", "Services Provided", "Method"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        _style_header_row(ws, 1, len(headers))

        for row_idx, org in enumerate(orgs, start=2):
            values = [org.get("name", ""), org.get("services_provided", ""), org.get("method", "")]
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col, value=val)
                cell.font = _body_font()
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = _thin_border()

        ws.column_dimensions["A"].width = 30
        ws.column_dimensions["B"].width = 55
        ws.column_dimensions["C"].width = 18

    # ── Sheet 6: Risk Summary ──────────────────────────────────────────────
    def _build_risk_sheet(self, wb, analysis: Analysis):
        ws = wb.create_sheet("Risk Summary")
        risks = json.loads(analysis.risk_areas or "[]")

        headers = ["Risk Area", "Severity", "Description"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        _style_header_row(ws, 1, len(headers))

        severity_colors = {"High": RED_LIGHT, "Medium": ORANGE_LIGHT, "Low": YELLOW_LIGHT}

        for row_idx, risk in enumerate(risks, start=2):
            severity = risk.get("severity", "Low")
            values = [risk.get("area", ""), severity, risk.get("description", "")]
            fill_color = severity_colors.get(severity, GRAY_LIGHT)
            for col, val in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col, value=val)
                cell.font = _body_font()
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.border = _thin_border()
                cell.fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

        ws.column_dimensions["A"].width = 30
        ws.column_dimensions["B"].width = 14
        ws.column_dimensions["C"].width = 65


export_service = ExportService()
