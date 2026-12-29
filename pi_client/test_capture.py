from pathlib import Path
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

from pi_client.capture import crop_and_deskew, post_to_scan, run_capture


def _write_test_image(path: Path) -> None:
    img = np.full((140, 320, 3), 245, dtype=np.uint8)
    cv2.putText(img, "Pi Note", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (20, 20, 20), 2)
    cv2.imwrite(str(path), img)


def test_crop_and_deskew_preserves_valid_image(tmp_path):
    img_path = tmp_path / "raw.png"
    _write_test_image(img_path)
    img = cv2.imread(str(img_path))
    out = crop_and_deskew(img)
    assert out is not None
    assert out.shape[0] > 0 and out.shape[1] > 0


def test_run_capture_posts_to_scan(tmp_path):
    img_path = tmp_path / "sample.png"
    _write_test_image(img_path)

    fake_resp = MagicMock()
    fake_resp.ok = True
    fake_resp.json.return_value = {
        "data": {"note_id": 7, "raw_text": "Pi Note"},
        "error": None,
    }

    with patch("pi_client.capture.requests.post", return_value=fake_resp) as mock_post:
        result = run_capture(
            backend_url="http://192.168.1.50:5000",
            input_image=img_path,
            work_dir=tmp_path / "captures",
        )

    assert result["note_id"] == 7
    mock_post.assert_called_once()
    assert mock_post.call_args.args[0] == "http://192.168.1.50:5000/api/v1/scan"
