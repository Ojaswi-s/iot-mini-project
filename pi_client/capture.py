"""Raspberry Pi capture client for AI Notes Digitizer.

Scoped strictly to the Pi side of the Solution Document architecture:
[Pi Camera] -> [OpenCV crop & deskew] -> [HTTP POST /api/v1/scan] -> [HTTP POST /api/v1/structure]
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import cv2
import numpy as np
import requests


def capture_from_camera(output_path: Path, camera_index: int = 0) -> Path:
    """Capture a single frame from Picamera2 (if on Raspberry Pi) or OpenCV VideoCapture."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from picamera2 import Picamera2  # type: ignore

        picam2 = Picamera2()
        config = picam2.create_still_configuration()
        picam2.configure(config)
        picam2.start()
        picam2.capture_file(str(output_path))
        picam2.stop()
        return output_path
    except ImportError:
        pass

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError("Could not open camera device.")
    try:
        ok, frame = cap.read()
        if not ok or frame is None:
            raise RuntimeError("Failed to capture frame from camera.")
        cv2.imwrite(str(output_path), frame)
        return output_path
    finally:
        cap.release()


def crop_and_deskew(image: np.ndarray, margin_ratio: float = 0.02) -> np.ndarray:
    """Trim outer border margins and deskew the captured page using OpenCV."""
    if image is None or image.size == 0:
        raise ValueError("Empty image provided for preprocessing.")

    h, w = image.shape[:2]
    dy = int(h * margin_ratio)
    dx = int(w * margin_ratio)
    cropped = image[dy : h - dy, dx : w - dx] if (h - 2 * dy > 10 and w - 2 * dx > 10) else image

    gray = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY) if cropped.ndim == 3 else cropped
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(mask > 0))
    if len(coords) < 20:
        return cropped

    angle = cv2.minAreaRect(coords)[-1]
    angle = -(90 + angle) if angle < -45 else -angle
    if abs(angle) < 0.5 or abs(angle) > 45:
        return cropped

    ch, cw = cropped.shape[:2]
    matrix = cv2.getRotationMatrix2D((cw // 2, ch // 2), angle, 1.0)
    return cv2.warpAffine(
        cropped,
        matrix,
        (cw, ch),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def preprocess_capture(input_path: Path, output_path: Path) -> Path:
    """Load captured image, crop/deskew it, and write the preprocessed file."""
    image = cv2.imread(str(input_path))
    if image is None:
        raise ValueError(f"Could not read captured image: {input_path}")
    processed = crop_and_deskew(image)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), processed)
    return output_path


def post_to_scan(
    image_path: Path,
    backend_url: str,
    timeout_seconds: int = 30,
) -> Dict[str, Any]:
    """POST the preprocessed image to the backend /api/v1/scan endpoint."""
    endpoint = f"{backend_url.rstrip('/')}/api/v1/scan"
    with image_path.open("rb") as f:
        response = requests.post(
            endpoint,
            files={"image": (image_path.name, f, "image/png")},
            timeout=timeout_seconds,
        )

    payload = response.json()
    if not response.ok or payload.get("error"):
        raise RuntimeError(payload.get("error") or f"Scan failed ({response.status_code})")
    return payload["data"]


def post_structure(
    raw_text: str,
    note_id: int,
    backend_url: str,
    timeout_seconds: int = 60,
) -> Dict[str, Any]:
    """POST {raw_text, note_id} as JSON to the backend /api/v1/structure endpoint."""
    endpoint = f"{backend_url.rstrip('/')}/api/v1/structure"
    response = requests.post(
        endpoint,
        json={"raw_text": raw_text, "note_id": note_id},
        timeout=timeout_seconds,
    )

    payload = response.json()
    if not response.ok or payload.get("error"):
        raise RuntimeError(payload.get("error") or f"Structuring failed ({response.status_code})")
    return payload["data"]


def run_capture(
    backend_url: str,
    input_image: Optional[Path] = None,
    work_dir: Path = Path("captures"),
) -> Dict[str, Any]:
    """Capture (or load), preprocess, scan via /api/v1/scan, and structure via /api/v1/structure."""
    raw_path = input_image or capture_from_camera(work_dir / "raw_capture.png")
    processed_path = preprocess_capture(raw_path, work_dir / "preprocessed_capture.png")
    scan_result = post_to_scan(processed_path, backend_url=backend_url)
    return post_structure(
        raw_text=scan_result["raw_text"],
        note_id=scan_result["note_id"],
        backend_url=backend_url,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Raspberry Pi capture client for AI Notes Digitizer")
    parser.add_argument(
        "--backend-url",
        default=os.getenv("BACKEND_URL", "http://127.0.0.1:5000"),
        help="Base URL of the backend API over local Wi-Fi (e.g. http://192.168.1.50:5000)",
    )
    parser.add_argument(
        "--image",
        type=Path,
        default=None,
        help="Optional existing image path to skip hardware camera capture",
    )
    args = parser.parse_args()

    try:
        result = run_capture(backend_url=args.backend_url, input_image=args.image)
        print(f"Scan complete. Note ID: {result.get('note_id')}")
        return 0
    except Exception as exc:
        print(f"Capture error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
