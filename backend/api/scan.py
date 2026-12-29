import uuid
from pathlib import Path
from flask import Blueprint, current_app, request
from werkzeug.utils import secure_filename
from models.db import create_note
from services.ocr_service import OCRError, extract_text_from_image
from utils.rate_limit import rate_limit
from utils.responses import error_response, success_response

scan_bp = Blueprint("scan", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp", "tiff"}


def _is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@scan_bp.route("/scan", methods=["POST"])
@rate_limit("scan")
def scan_note():
    """Accept an image upload, run OpenCV + Tesseract OCR, save note, and return raw text."""
    if "image" not in request.files:
        return error_response("Missing 'image' file in multipart form data.", 400)

    file = request.files["image"]
    if not file or not file.filename:
        return error_response("No image file selected.", 400)

    if not _is_allowed_file(file.filename):
        return error_response(
            "Unsupported image format. Allowed: png, jpg, jpeg, webp, bmp, tiff.",
            400,
        )

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_name = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex}_{safe_name}"
    saved_path = upload_dir / unique_name
    file.save(str(saved_path))

    try:
        raw_text = extract_text_from_image(
            str(saved_path),
            tesseract_cmd=current_app.config.get("TESSERACT_CMD", ""),
            log_file=current_app.config.get("LOG_FILE", ""),
            ocr_engine=current_app.config.get("OCR_ENGINE", "gemini"),
            gemini_api_key=current_app.config.get("GEMINI_API_KEY", ""),
            gemini_model=current_app.config.get("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        )
    except OCRError as exc:
        return error_response(str(exc), 500)

    note_id = create_note(
        db_path=current_app.config["DATABASE_PATH"],
        raw_text=raw_text,
        image_path=str(saved_path),
    )

    return success_response(
        {
            "note_id": note_id,
            "image_path": str(saved_path),
            "raw_text": raw_text,
        },
        status_code=201,
    )
