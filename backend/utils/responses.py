from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Tuple
from flask import Response, jsonify


def success_response(data: Any, status_code: int = 200) -> Tuple[Response, int]:
    """Return the standard API success envelope: { 'data': ..., 'error': null }."""
    return jsonify({"data": data, "error": None}), status_code


def error_response(message: str, status_code: int = 400) -> Tuple[Response, int]:
    """Return the standard API error envelope: { 'data': null, 'error': 'message' }."""
    return jsonify({"data": None, "error": message}), status_code


def log_failure(
    log_file: str,
    error_type: str,
    detail: str,
    image_path: Optional[str] = None,
) -> None:
    """Append a structured failure entry (timestamp, error type, image path) to the log file."""
    if not log_file:
        return
    path = Path(log_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).isoformat()
    img_part = f" | image_path={image_path}" if image_path else ""
    line = f"[{timestamp}] {error_type}{img_part} | {detail}\n"
    with path.open("a", encoding="utf-8") as f:
        f.write(line)
