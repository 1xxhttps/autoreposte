"""Optional Gemini adapter. Core forwarding never depends on Gemini."""
import logging
logger = logging.getLogger(__name__)

async def extract_image_text(image_bytes: bytes, api_key: str) -> str:
    if not api_key:
        return ""
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=["Extract visible text verbatim. Do not infer missing odds or selections.", 
                      {"mime_type": "image/jpeg", "data": image_bytes}],
        )
        return (response.text or "").strip()
    except Exception as exc:
        logger.warning("Gemini OCR unavailable (%s)", type(exc).__name__)
        return ""
