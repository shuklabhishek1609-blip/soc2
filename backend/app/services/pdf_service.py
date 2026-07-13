import pdfplumber
import fitz  # PyMuPDF
import base64
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PDFExtractionResult:
    full_text: str
    page_count: int
    tables_markdown: str
    pages: List[str] = field(default_factory=list)
    is_scanned: bool = False
    page_images: List[str] = field(default_factory=list)  # base64 encoded PNGs


class PDFService:
    SCANNED_THRESHOLD = 50  # avg chars per page — below this = scanned

    def extract_text(self, file_path: str) -> PDFExtractionResult:
        # First try PyMuPDF — handles more PDF types than pdfplumber
        pages, page_count = self._extract_with_pymupdf(file_path)
        full_text = "\n\n".join(pages)
        avg_chars = len(full_text.replace("=== Page", "").strip()) / max(page_count, 1)

        # If PyMuPDF got good text, use it
        if avg_chars >= self.SCANNED_THRESHOLD:
            return PDFExtractionResult(
                full_text=full_text,
                page_count=page_count,
                tables_markdown="",
                pages=pages,
                is_scanned=False,
            )

        # Fall back to pdfplumber for table extraction on text PDFs
        plumber_pages, all_tables_md = self._extract_with_pdfplumber(file_path)
        plumber_text = "\n\n".join(plumber_pages)
        plumber_avg = len(plumber_text.replace("=== Page", "").strip()) / max(page_count, 1)

        if plumber_avg >= self.SCANNED_THRESHOLD:
            return PDFExtractionResult(
                full_text=plumber_text,
                page_count=page_count,
                tables_markdown="\n\n".join(all_tables_md),
                pages=plumber_pages,
                is_scanned=False,
            )

        # Truly scanned — use images
        result = PDFExtractionResult(
            full_text=full_text,
            page_count=page_count,
            tables_markdown="",
            pages=pages,
            is_scanned=True,
        )
        result.page_images = self._render_pages_as_images(file_path)
        return result

    def _extract_with_pymupdf(self, file_path: str):
        pages = []
        doc = fitz.open(file_path)
        page_count = len(doc)
        for i, page in enumerate(doc):
            text = page.get_text("text") or ""
            pages.append(f"=== Page {i+1} ===\n{text}")
        doc.close()
        return pages, page_count

    def _extract_with_pdfplumber(self, file_path: str):
        pages = []
        all_tables_md = []
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text() or ""
                tables = page.extract_tables()
                page_tables_md = []
                for table in tables:
                    if table:
                        md = self._table_to_markdown(table)
                        if md:
                            page_tables_md.append(md)
                            all_tables_md.append(f"[Page {i+1} Table]\n{md}")
                page_content = f"=== Page {i+1} ===\n{page_text}"
                if page_tables_md:
                    page_content += "\n\n[Tables on this page]\n" + "\n\n".join(page_tables_md)
                pages.append(page_content)
        return pages, all_tables_md

    def _render_pages_as_images(self, file_path: str) -> List[str]:
        """Render each PDF page as a base64 PNG using PyMuPDF."""
        images = []
        doc = fitz.open(file_path)
        for page in doc:
            # Render at 150 DPI — good quality, reasonable size
            mat = fitz.Matrix(150 / 72, 150 / 72)
            pix = page.get_pixmap(matrix=mat)
            img_bytes = pix.tobytes("png")
            images.append(base64.b64encode(img_bytes).decode("utf-8"))
        doc.close()
        return images

    def _table_to_markdown(self, table: List) -> str:
        if not table or not table[0]:
            return ""

        rows = []
        header = table[0]
        header = [str(c).strip() if c else "" for c in header]
        rows.append("| " + " | ".join(header) + " |")
        rows.append("| " + " | ".join(["---"] * len(header)) + " |")

        for row in table[1:]:
            if row:
                cells = [str(c).strip().replace("\n", " ") if c else "" for c in row]
                rows.append("| " + " | ".join(cells) + " |")

        return "\n".join(rows)

    def chunk_for_claude(self, extraction: PDFExtractionResult) -> tuple:
        """Returns (controls_chunk, metadata_chunk)."""
        if extraction.is_scanned:
            # Return image batches instead
            return extraction.page_images, extraction.page_images

        full_text = extraction.full_text
        char_limit = 400_000

        if len(full_text) <= char_limit:
            return full_text, full_text

        pages = extraction.pages
        metadata_pages = pages[:20]
        metadata_chunk = "\n\n".join(metadata_pages)

        control_keywords = ["exception", "deviation", "no exception", "CC", "A1.", "PI", "C1.", "P1.", "tested"]
        control_pages = []
        for page in pages:
            if any(kw.lower() in page.lower() for kw in control_keywords):
                control_pages.append(page)

        controls_chunk = "\n\n".join(control_pages)
        if len(controls_chunk) > char_limit:
            controls_chunk = controls_chunk[:char_limit]

        return controls_chunk, metadata_chunk
