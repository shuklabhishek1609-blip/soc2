import asyncio
import sys
from app.services.pdf_service import PDFService
from app.services.ai_service import AIService

async def test(pdf_path: str):
    print("=== Testing PDF extraction ===")
    pdf = PDFService()
    result = pdf.extract_text(pdf_path)
    print(f"Pages: {result.page_count}, Scanned: {result.is_scanned}")

    print("\n=== Testing AI extraction ===")
    controls_chunk, metadata_chunk = pdf.chunk_for_claude(result)

    ai = AIService()

    async def progress(pct, step):
        print(f"  [{pct}%] {step}")

    data = await ai.extract_soc2_data(controls_chunk, metadata_chunk, progress)
    meta = data.pop("_meta", {})
    print(f"\n=== Results ===")
    print(f"Org: {data.get('service_org_name')}")
    print(f"Report type: {data.get('report_type')}")
    print(f"Opinion: {data.get('auditor_opinion')}")
    print(f"Controls found: {len(data.get('controls_tested', []))}")
    print(f"Exceptions found: {len(data.get('exceptions_noted', []))}")
    print(f"Tokens used: {meta.get('token_count_input')} in / {meta.get('token_count_output')} out")
    if data.get('controls_tested'):
        print(f"\nSample control: {data['controls_tested'][0]}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_analysis.py <path_to_pdf>")
        sys.exit(1)
    asyncio.run(test(sys.argv[1]))
