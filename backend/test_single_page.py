import asyncio
import anthropic
from app.config import settings
from app.services.pdf_service import PDFService

async def test(pdf_path: str):
    pdf = PDFService()
    result = pdf.extract_text(pdf_path)
    print(f"Pages: {result.page_count}, Scanned: {result.is_scanned}")
    print(f"Images extracted: {len(result.page_images)}")

    if not result.page_images:
        print("No images extracted!")
        return

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    # Test just page 1
    print("\nTesting single page (page 1)...")
    try:
        response = await client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": result.page_images[0],
                        },
                    },
                    {"type": "text", "text": "What text do you see on this page? Describe what this document is."}
                ]
            }]
        )
        print("SUCCESS!")
        print(response.content[0].text[:500])
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    import sys
    asyncio.run(test(sys.argv[1]))
