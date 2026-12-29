from flask import Blueprint, current_app, request
from models.db import get_note_by_id
from services.notion_service import NotionServiceError, export_note_to_notion
from utils.responses import error_response, success_response

export_bp = Blueprint("export", __name__)


@export_bp.route("/notes/<int:note_id>/export-notion", methods=["POST"])
def export_to_notion(note_id: int):
    """Push a note's outline, flashcards database, and flowchart image to Notion."""
    db_path = current_app.config["DATABASE_PATH"]
    note = get_note_by_id(db_path, note_id)
    if note is None:
        return error_response("Note not found.", 404)

    payload = request.get_json(silent=True) or {}
    notion_token = payload.get("notion_token") or current_app.config.get("NOTION_TOKEN", "")
    parent_page_id = payload.get("parent_page_id") or current_app.config.get(
        "NOTION_PARENT_PAGE_ID", ""
    )

    try:
        result = export_note_to_notion(
            note=note,
            notion_token=notion_token,
            parent_page_id=parent_page_id,
            log_file=current_app.config.get("LOG_FILE", ""),
        )
    except NotionServiceError as exc:
        return error_response(str(exc), exc.status_code)

    return success_response(result, status_code=200)
