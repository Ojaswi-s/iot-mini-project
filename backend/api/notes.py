from flask import Blueprint, current_app, request
from models.db import (
    create_note,
    get_note_by_id,
    list_notes,
    replace_flashcards,
    update_note_structure,
)
from services.llm_service import LLMServiceError, simplify_outline, structure_text
from utils.rate_limit import rate_limit
from utils.responses import error_response, success_response

notes_bp = Blueprint("notes", __name__)


@notes_bp.route("/structure", methods=["POST"])
@rate_limit("structure")
def structure_note():
    """Take raw text, run LLM structuring + schema validation, and persist to SQLite."""
    payload = request.get_json(silent=True) or {}
    raw_text = payload.get("raw_text")
    note_id = payload.get("note_id")

    if not isinstance(raw_text, str) or not raw_text.strip():
        return error_response("'raw_text' must be a non-empty string.", 400)

    db_path = current_app.config["DATABASE_PATH"]
    if note_id is not None:
        if not isinstance(note_id, int) or get_note_by_id(db_path, note_id) is None:
            return error_response("Note not found.", 404)

    try:
        structured = structure_text(raw_text.strip(), current_app.config)
    except LLMServiceError as exc:
        return error_response(str(exc), 502)

    category = structured.get("category")
    flashcards = structured.get("flashcards", [])

    if note_id is not None:
        update_note_structure(db_path, note_id, structured, category=category)
        status_code = 200
    else:
        note_id = create_note(
            db_path=db_path,
            raw_text=raw_text.strip(),
            structured_json=structured,
            category=category,
        )
        status_code = 201

    replace_flashcards(db_path, note_id, flashcards)

    return success_response({"note_id": note_id, **structured}, status_code=status_code)


@notes_bp.route("/simplify", methods=["POST"])
def simplify_note_outline():
    """Take outline text (or structured outline) + reading_level and return simplified outline."""
    payload = request.get_json(silent=True) or {}
    outline = payload.get("outline") or payload.get("outline_text")
    reading_level = payload.get("reading_level")

    if not outline:
        return error_response("'outline' is required.", 400)
    if not isinstance(reading_level, str) or not reading_level.strip():
        return error_response("'reading_level' must be a non-empty string.", 400)

    try:
        simplified = simplify_outline(outline, reading_level.strip(), current_app.config)
    except LLMServiceError as exc:
        return error_response(str(exc), 502)

    return success_response(simplified, status_code=200)


@notes_bp.route("/notes", methods=["GET"])
def get_all_notes():
    """List all saved notes."""
    notes = list_notes(current_app.config["DATABASE_PATH"])
    return success_response(notes, status_code=200)


@notes_bp.route("/notes/<int:note_id>", methods=["GET"])
def get_single_note(note_id: int):
    """Retrieve one note's full structured content and flashcards."""
    note = get_note_by_id(current_app.config["DATABASE_PATH"], note_id)
    if note is None:
        return error_response("Note not found.", 404)
    return success_response(note, status_code=200)
