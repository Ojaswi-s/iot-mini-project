import base64
import mimetypes
from pathlib import Path
import pytesseract
import requests
from utils.image_preprocessing import preprocess_image
from utils.responses import log_failure


class OCRError(Exception):
    """Raised when image preprocessing or OCR extraction fails."""


def extract_text_with_gemini(
    image_path: str,
    api_key: str,
    model: str = "gemini-3.1-flash-lite",
    log_file: str = "",
) -> str:
    """Extract handwritten or printed text from an image using Gemini Vision."""
    if not api_key:
        raise OCRError("GEMINI_API_KEY is not configured for Gemini Vision OCR.")

    path = Path(image_path)
    if not path.is_file():
        log_failure(log_file, "ImageNotFoundError", f"File missing: {image_path}", image_path=image_path)
        raise OCRError("Uploaded image file could not be found.")

    mime_type, _ = mimetypes.guess_type(str(path))
    if not mime_type or not mime_type.startswith("image/"):
        mime_type = "image/png"

    try:
        image_b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        models = [model]
        for candidate in ("gemini-3.5-flash-lite", "gemini-flash-lite-latest"):
            if candidate not in models:
                models.append(candidate)

        response = None
        last_exc = None
        for m in models:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{m}:generateContent"
            )
            try:
                resp = requests.post(
                    url,
                    params={"key": api_key},
                    json={
                        "contents": [
                            {
                                "parts": [
                                    {
                                        "text": (
                                            "Transcribe all handwritten and printed text from this note image "
                                            "accurately. Preserve headings, bullet points, and line breaks. "
                                            "Return ONLY the transcribed text with no extra commentary."
                                        )
                                    },
                                    {
                                        "inline_data": {
                                            "mime_type": mime_type,
                                            "data": image_b64,
                                        }
                                    },
                                ]
                            }
                        ],
                        "generationConfig": {"temperature": 0.0},
                    },
                    timeout=30,
                )
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
                last_exc = exc
                continue
            if resp.status_code in (429, 500, 502, 503, 504):
                last_exc = RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]}")
                continue
            response = resp
            break

        if response is None:
            log_failure(log_file, "GeminiVisionOCRError", str(last_exc), image_path=image_path)
            raise OCRError("Gemini Vision OCR timed out. Please try again.")
        if not response.ok:
            log_failure(
                log_file,
                "GeminiVisionOCRError",
                f"HTTP {response.status_code}: {response.text[:300]}",
                image_path=image_path,
            )
            raise OCRError("Gemini Vision OCR request failed.")

        payload = response.json()
        candidates = payload.get("candidates") or []
        if not candidates:
            raise OCRError("Gemini Vision returned no text for this image.")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    except OCRError:
        raise
    except Exception as exc:
        log_failure(log_file, type(exc).__name__, str(exc), image_path=image_path)
        raise OCRError("OCR text extraction failed.") from exc


def extract_text_from_image(
    image_path: str,
    tesseract_cmd: str = "",
    log_file: str = "",
    ocr_engine: str = "tesseract",
    gemini_api_key: str = "",
    gemini_model: str = "gemini-3.1-flash-lite",
) -> str:
    """Extract text from a note image using Gemini Vision or OpenCV + Tesseract."""
    engine = (ocr_engine or "tesseract").lower()
    if engine == "gemini":
        return extract_text_with_gemini(
            image_path=image_path,
            api_key=gemini_api_key,
            model=gemini_model,
            log_file=log_file,
        )

    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        processed = preprocess_image(image_path)
    except (FileNotFoundError, ValueError) as exc:
        log_failure(log_file, "ImagePreprocessingError", str(exc), image_path=image_path)
        raise OCRError("Could not read or preprocess the uploaded image.") from exc
    except Exception as exc:
        log_failure(log_file, type(exc).__name__, str(exc), image_path=image_path)
        raise OCRError("Image preprocessing failed unexpectedly.") from exc

    try:
        raw_text = pytesseract.image_to_string(processed, config="--psm 6")
    except pytesseract.TesseractNotFoundError as exc:
        log_failure(log_file, "TesseractNotFoundError", str(exc), image_path=image_path)
        raise OCRError(
            "OCR engine (Tesseract) is not installed or not found on PATH."
        ) from exc
    except Exception as exc:
        log_failure(log_file, type(exc).__name__, str(exc), image_path=image_path)
        raise OCRError("OCR text extraction failed.") from exc

    return raw_text.strip()
