import json
import time
import asyncio
from typing import Callable, Awaitable, Any, List, Union
import anthropic
from app.config import settings
from app.utils.prompts import SYSTEM_PROMPT, CONTROLS_EXTRACTION_PROMPT, METADATA_EXTRACTION_PROMPT
from app.utils.exceptions import AnalysisException


class AIService:
    MODEL = "claude-sonnet-4-6"
    OCR_MODEL = "claude-haiku-4-5-20251001"  # cheap model for image transcription
    BATCH_SIZE = 1  # process one page at a time for scanned PDFs

    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def extract_soc2_data(
        self,
        controls_chunk: Union[str, List[str]],
        metadata_chunk: Union[str, List[str]],
        progress_callback: Callable[[int, str], Awaitable[None]],
    ) -> dict:
        start_time = time.time()

        # Detect if we're dealing with images (scanned PDF)
        is_scanned = isinstance(controls_chunk, list)

        await progress_callback(30, "Extracting controls matrix...")

        try:
            if is_scanned:
                result = await self._extract_from_images(controls_chunk, progress_callback)
            else:
                controls_task = self._extract_controls(controls_chunk)
                metadata_task = self._extract_metadata(metadata_chunk)
                controls_result, metadata_result = await asyncio.gather(controls_task, metadata_task)

                controls_data = self._parse_json_response(controls_result.content[0].text)
                metadata_data = self._parse_json_response(metadata_result.content[0].text)
                result = self._merge_results(controls_data, metadata_data)

                result["_meta"] = {
                    "ai_model_used": self.MODEL,
                    "processing_time_ms": int((time.time() - start_time) * 1000),
                    "token_count_input": controls_result.usage.input_tokens + metadata_result.usage.input_tokens,
                    "token_count_output": controls_result.usage.output_tokens + metadata_result.usage.output_tokens,
                }
        except Exception as e:
            raise AnalysisException(f"AI extraction failed: {str(e)}")

        await progress_callback(95, "Finalizing analysis...")
        result.setdefault("_meta", {})["processing_time_ms"] = int((time.time() - start_time) * 1000)
        return result

    async def _extract_from_images(
        self,
        page_images: List[str],
        progress_callback: Callable[[int, str], Awaitable[None]],
    ) -> dict:
        """Process scanned PDF by sending pages as images to Claude vision."""
        total_pages = len(page_images)
        all_text_chunks = []
        total_input_tokens = 0
        total_output_tokens = 0

        # Process pages one at a time (batching triggers content filter)
        for i, img_b64 in enumerate(page_images):
            pct = 30 + int((i / total_pages) * 40)
            if i % 5 == 0:
                await progress_callback(pct, f"Reading page {i + 1} of {total_pages}...")

            content = [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": img_b64,
                    },
                },
                {
                    "type": "text",
                    "text": "Transcribe all text visible on this SOC2 audit report page. Preserve tables, control IDs, and test results exactly as shown.",
                },
            ]

            try:
                response = await self.client.messages.create(
                    model=self.OCR_MODEL,
                    max_tokens=2048,
                    messages=[{"role": "user", "content": content}],
                )
                all_text_chunks.append(response.content[0].text)
                total_input_tokens += response.usage.input_tokens
                total_output_tokens += response.usage.output_tokens
            except Exception:
                # Skip pages that fail, continue with the rest
                continue

        # Now extract structured SOC2 data from the combined text
        await progress_callback(72, "Extracting compliance data...")
        full_text = "\n\n".join(all_text_chunks)

        controls_result, metadata_result = await asyncio.gather(
            self._extract_controls(full_text),
            self._extract_metadata(full_text),
        )

        total_input_tokens += controls_result.usage.input_tokens + metadata_result.usage.input_tokens
        total_output_tokens += controls_result.usage.output_tokens + metadata_result.usage.output_tokens

        controls_data = self._parse_json_response(controls_result.content[0].text)
        metadata_data = self._parse_json_response(metadata_result.content[0].text)
        merged = self._merge_results(controls_data, metadata_data)

        merged["_meta"] = {
            "ai_model_used": self.MODEL,
            "token_count_input": total_input_tokens,
            "token_count_output": total_output_tokens,
        }
        return merged

    async def _extract_controls(self, text: str) -> Any:
        return await self.client.messages.create(
            model=self.MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": CONTROLS_EXTRACTION_PROMPT.format(report_text=text)}],
        )

    async def _extract_metadata(self, text: str) -> Any:
        return await self.client.messages.create(
            model=self.MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": METADATA_EXTRACTION_PROMPT.format(report_text=text)}],
        )

    def _parse_json_response(self, text: str) -> dict:
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1 and end > start:
                try:
                    return json.loads(text[start:end])
                except json.JSONDecodeError:
                    pass
            return {}

    def _merge_results(self, controls_data: dict, metadata_data: dict) -> dict:
        merged = {**metadata_data}
        merged["controls_tested"] = controls_data.get("controls_tested", [])

        controls_exceptions = controls_data.get("exceptions_noted", [])
        metadata_exceptions = metadata_data.get("exceptions_noted", [])

        seen_ids = {e.get("control_id") for e in controls_exceptions}
        for exc in metadata_exceptions:
            if exc.get("control_id") not in seen_ids:
                controls_exceptions.append(exc)

        merged["exceptions_noted"] = controls_exceptions
        return merged
