import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app
from services.llm_service import LLMServiceError, classify_document, structure_text
from services.notion_service import NotionServiceError, export_note_to_notion
from services.ocr_service import extract_text_from_image
from utils.image_preprocessing import (
    binarize_image,
    deskew_image,
    enhance_contrast,
    preprocess_image,
)


VALID_STRUCTURED_RESPONSE = {
    "title": "Photosynthesis Overview",
    "category": "lecture_notes",
    "target_audience": "student",
    "recommended_template": "study_cards",
    "outline": [
        {
            "heading": "Light Reactions",
            "points": ["Occur in thylakoid membranes", "Produce ATP and NADPH"],
            "subsections": [
                {"heading": "Photosystems", "points": ["PSII splits water"]}
            ],
        }
    ],
    "flowchart": {
        "nodes": [
            {"id": "n1", "label": "Sunlight + H2O", "type": "concept"},
            {"id": "n2", "label": "ATP + NADPH", "type": "process"},
        ],
        "edges": [{"from": "n1", "to": "n2", "label": "drives"}],
    },
    "flashcards": [
        {
            "question": "Where do light reactions occur?",
            "answer": "In the thylakoid membranes.",
        }
    ],
}


@pytest.fixture()
def client(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(tmp_path / "test.db"),
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "LOG_FILE": str(tmp_path / "errors.log"),
            "RATE_LIMIT_PER_MINUTE": 100,
            "NOTION_TOKEN": "",
            "NOTION_PARENT_PAGE_ID": "",
        }
    )
    with app.test_client() as test_client:
        yield test_client


def _make_sample_image(path: Path, brightness: int = 240, draw_skewed: bool = False):
    img = np.full((120, 300, 3), brightness, dtype=np.uint8)
    cv2.putText(img, "Notes", (40, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (20, 20, 20), 3)
    if draw_skewed:
        center = (150, 60)
        mat = cv2.getRotationMatrix2D(center, 8.0, 1.0)
        img = cv2.warpAffine(img, mat, (300, 120), borderValue=(brightness, brightness, brightness))
    cv2.imwrite(str(path), img)


def test_image_preprocessing_clear_skewed_low_light(tmp_path):
    clear_path = tmp_path / "clear.png"
    low_light_path = tmp_path / "low_light.png"
    skewed_path = tmp_path / "skewed.png"

    _make_sample_image(clear_path, brightness=240)
    _make_sample_image(low_light_path, brightness=70)
    _make_sample_image(skewed_path, brightness=240, draw_skewed=True)

    for p in (clear_path, low_light_path, skewed_path):
        out = preprocess_image(str(p))
        assert out.ndim == 2
        assert out.shape == (120, 300)
        assert set(np.unique(out)).issubset({0, 255})

    # Direct helper checks
    gray = cv2.imread(str(low_light_path), cv2.IMREAD_GRAYSCALE)
    enhanced = enhance_contrast(gray)
    binary = binarize_image(enhanced)
    deskewed = deskew_image(binary)
    assert deskewed.shape == gray.shape


def test_llm_retry_on_invalid_json(tmp_path):
    calls = {"count": 0}

    def fake_llm(prompt, _config):
        calls["count"] += 1
        if calls["count"] == 1:
            return "Sure! Here is the JSON: not valid json"
        return json.dumps(VALID_STRUCTURED_RESPONSE)

    config = {
        "PROMPTS_DIR": str(BACKEND_DIR / "prompts"),
        "LOG_FILE": str(tmp_path / "llm.log"),
    }
    result = structure_text("Photosynthesis converts light...", config, llm_caller=fake_llm)
    assert calls["count"] == 2
    assert result["category"] == "lecture_notes"


def test_llm_fails_after_second_invalid_json(tmp_path):
    def always_bad(_prompt, _config):
        return "still not json"

    config = {
        "PROMPTS_DIR": str(BACKEND_DIR / "prompts"),
        "LOG_FILE": str(tmp_path / "llm_fail.log"),
    }
    with pytest.raises(LLMServiceError):
        structure_text("Some notes", config, llm_caller=always_bad)
    assert (tmp_path / "llm_fail.log").is_file()


def test_classify_document_returns_category_and_template(tmp_path):
    def fake_classify(_prompt, _config):
        return json.dumps(
            {
                "category": "lesson_plan",
                "target_audience": "teacher",
                "recommended_template": "lesson_handout",
            }
        )

    config = {
        "PROMPTS_DIR": str(BACKEND_DIR / "prompts"),
        "LOG_FILE": str(tmp_path / "classify.log"),
    }
    res = classify_document("Objective: Teach photosynthesis.", config, llm_caller=fake_classify)
    assert res["category"] == "lesson_plan"
    assert res["target_audience"] == "teacher"
    assert res["recommended_template"] == "lesson_handout"


def test_scan_endpoint_success_and_error_envelope(client, tmp_path):
    # Missing file returns standard error envelope
    resp_missing = client.post("/api/v1/scan")
    assert resp_missing.status_code == 400
    assert resp_missing.get_json()["data"] is None
    assert resp_missing.get_json()["error"]

    # Valid upload with mocked OCR
    img_path = tmp_path / "sample.png"
    _make_sample_image(img_path)
    with patch("api.scan.extract_text_from_image", return_value="Mocked OCR text"):
        with img_path.open("rb") as f:
            resp = client.post(
                "/api/v1/scan",
                data={"image": (io.BytesIO(f.read()), "sample.png")},
                content_type="multipart/form-data",
            )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["error"] is None
    assert body["data"]["raw_text"] == "Mocked OCR text"
    assert isinstance(body["data"]["note_id"], int)


def test_structure_simplify_and_notes_endpoints(client):
    # Structure creates note + flashcards
    with patch("api.notes.structure_text", return_value=VALID_STRUCTURED_RESPONSE):
        resp = client.post(
            "/api/v1/structure",
            json={"raw_text": "Light reactions occur in thylakoid membranes."},
        )
    assert resp.status_code == 201
    data = resp.get_json()["data"]
    note_id = data["note_id"]
    assert data["title"] == "Photosynthesis Overview"

    # GET /api/v1/notes
    list_resp = client.get("/api/v1/notes")
    assert list_resp.status_code == 200
    notes = list_resp.get_json()["data"]
    assert len(notes) == 1
    assert notes[0]["id"] == note_id
    assert notes[0]["category"] == "lecture_notes"

    # GET /api/v1/notes/<id>
    detail_resp = client.get(f"/api/v1/notes/{note_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.get_json()["data"]
    assert detail["structured_json"]["title"] == "Photosynthesis Overview"
    assert len(detail["flashcards"]) == 1

    # Missing note returns 404 envelope
    missing_resp = client.get("/api/v1/notes/9999")
    assert missing_resp.status_code == 404
    assert missing_resp.get_json() == {"data": None, "error": "Note not found."}

    # POST /api/v1/simplify
    mock_simplified = {
        "reading_level": "middle_school",
        "simplified_outline": [
            {"heading": "Light Reactions", "points": ["Plants use sunlight to make energy."]}
        ],
    }
    with patch("api.notes.simplify_outline", return_value=mock_simplified):
        simp_resp = client.post(
            "/api/v1/simplify",
            json={"outline": VALID_STRUCTURED_RESPONSE["outline"], "reading_level": "middle_school"},
        )
    assert simp_resp.status_code == 200
    assert simp_resp.get_json()["data"]["reading_level"] == "middle_school"


def test_notion_export_unconfigured_fails_gracefully(client):
    with patch("api.notes.structure_text", return_value=VALID_STRUCTURED_RESPONSE):
        resp = client.post(
            "/api/v1/structure",
            json={"raw_text": "Light reactions occur in thylakoid membranes."},
        )
    note_id = resp.get_json()["data"]["note_id"]

    export_resp = client.post(f"/api/v1/notes/{note_id}/export-notion")
    assert export_resp.status_code == 400
    body = export_resp.get_json()
    assert body["data"] is None
    assert "not configured" in body["error"].lower()


def test_notion_export_service_outline_db_and_flowchart(tmp_path):
    class FakePages:
        def __init__(self):
            self.created = []

        def create(self, **kwargs):
            self.created.append(kwargs)
            idx = len(self.created)
            return {"id": f"page_{idx}", "url": f"https://notion.so/page_{idx}"}

    class FakeDatabases:
        def __init__(self):
            self.created = []

        def create(self, **kwargs):
            self.created.append(kwargs)
            return {"id": "db_1"}

    class FakeFileUploads:
        def __init__(self):
            self.sent = []

        def create(self, **_kwargs):
            return {"id": "upload_1"}

        def send(self, **kwargs):
            self.sent.append(kwargs["file_upload_id"])

    class FakeBlocksChildren:
        def __init__(self):
            self.appended = []

        def append(self, **kwargs):
            self.appended.append(kwargs)

    class FakeBlocks:
        def __init__(self):
            self.children = FakeBlocksChildren()

    class FakeNotionClient:
        def __init__(self, _token):
            self.pages = FakePages()
            self.databases = FakeDatabases()
            self.file_uploads = FakeFileUploads()
            self.blocks = FakeBlocks()

    fake_client_holder = {}

    def factory(token):
        c = FakeNotionClient(token)
        fake_client_holder["client"] = c
        return c

    note = {
        "id": 1,
        "structured_json": VALID_STRUCTURED_RESPONSE,
        "flashcards": VALID_STRUCTURED_RESPONSE["flashcards"],
    }
    res = export_note_to_notion(
        note=note,
        notion_token="secret_test",
        parent_page_id="parent_123",
        log_file=str(tmp_path / "notion.log"),
        client_factory=factory,
    )
    assert res["page_id"] == "page_1"
    assert res["database_id"] == "db_1"
    assert res["flashcards_exported"] == 1
    assert res["flowchart_exported"] is True
    assert len(fake_client_holder["client"].databases.created) == 1
    assert fake_client_holder["client"].file_uploads.sent == ["upload_1"]


def test_gemini_provider_call_and_validation(tmp_path):
    class FakeResponse:
        ok = True
        status_code = 200
        text = ""

        def json(self):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": json.dumps(VALID_STRUCTURED_RESPONSE)}]
                        }
                    }
                ]
            }

    config = {
        "LLM_PROVIDER": "gemini",
        "GEMINI_API_KEY": "test_key",
        "GEMINI_MODEL": "gemini-2.0-flash",
        "PROMPTS_DIR": str(BACKEND_DIR / "prompts"),
        "LOG_FILE": str(tmp_path / "gemini.log"),
    }
    with patch("requests.post", return_value=FakeResponse()) as mock_post:
        result = structure_text("Photosynthesis notes", config)

    assert result["category"] == "lecture_notes"
    mock_post.assert_called_once()
    assert "gemini-2.0-flash:generateContent" in mock_post.call_args.args[0]


def test_gemini_vision_ocr_extracts_text(tmp_path):
    img_path = tmp_path / "handwritten.png"
    _make_sample_image(img_path)

    class FakeResponse:
        ok = True
        status_code = 200
        text = ""

        def json(self):
            return {
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": "Lecture 1: Ohm's Law\nV = I * R"}]
                        }
                    }
                ]
            }

    with patch("services.ocr_service.requests.post", return_value=FakeResponse()) as mock_post:
        text = extract_text_from_image(
            str(img_path),
            ocr_engine="gemini",
            gemini_api_key="test_key",
            gemini_model="gemini-2.0-flash",
            log_file=str(tmp_path / "ocr.log"),
        )

    assert "Ohm's Law" in text
    mock_post.assert_called_once()
