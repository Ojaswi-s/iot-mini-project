"""Optional Notion export service (isolated from the core OCR/LLM pipeline)."""

import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional
from PIL import Image, ImageDraw
from utils.responses import log_failure


class NotionServiceError(Exception):
    """Raised when Notion export fails or is not configured."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def _rich_text(content: str) -> List[Dict[str, Any]]:
    """Build a Notion rich_text array, truncating to Notion's 2000-char limit."""
    return [{"type": "text", "text": {"content": str(content)[:2000]}}]


def build_outline_blocks(structured_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Convert structured outline sections into Notion block objects."""
    blocks: List[Dict[str, Any]] = []
    category = structured_json.get("category")
    if category:
        blocks.append(
            {
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": _rich_text(f"Category: {category}"),
                },
            }
        )

    for section in structured_json.get("outline") or []:
        heading = section.get("heading", "").strip()
        if heading:
            blocks.append(
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {"rich_text": _rich_text(heading)},
                }
            )
        for point in section.get("points") or []:
            blocks.append(
                {
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {"rich_text": _rich_text(point)},
                }
            )
        for sub in section.get("subsections") or []:
            sub_heading = sub.get("heading", "").strip()
            if sub_heading:
                blocks.append(
                    {
                        "object": "block",
                        "type": "heading_3",
                        "heading_3": {"rich_text": _rich_text(sub_heading)},
                    }
                )
            for sp in sub.get("points") or []:
                blocks.append(
                    {
                        "object": "block",
                        "type": "bulleted_list_item",
                        "bulleted_list_item": {"rich_text": _rich_text(sp)},
                    }
                )
    return blocks


def render_flowchart_png(flowchart: Dict[str, Any], output_path: Path) -> Path:
    """Render flowchart nodes and edges to a clean PNG image using Pillow."""
    nodes = flowchart.get("nodes") or []
    edges = flowchart.get("edges") or []

    width = 900
    node_height = 54
    v_gap = 46
    margin = 40
    height = max(240, margin * 2 + max(len(nodes), 1) * (node_height + v_gap))

    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    if not nodes:
        draw.text((margin, margin), "No flowchart nodes available", fill=(60, 60, 60))
        img.save(str(output_path), format="PNG")
        return output_path

    positions: Dict[str, tuple] = {}
    box_w = 340
    box_x = (width - box_w) // 2

    for idx, node in enumerate(nodes):
        y0 = margin + idx * (node_height + v_gap)
        y1 = y0 + node_height
        draw.rounded_rectangle(
            [box_x, y0, box_x + box_w, y1],
            radius=10,
            fill=(238, 242, 255),
            outline=(79, 70, 229),
            width=2,
        )
        label = str(node.get("label", node.get("id", "")))[:45]
        draw.text((box_x + 16, y0 + 18), label, fill=(24, 28, 50))
        positions[node.get("id")] = (box_x + box_w // 2, y0, y1)

    for edge in edges:
        src = positions.get(edge.get("from"))
        dst = positions.get(edge.get("to"))
        if not src or not dst:
            continue
        x_mid = src[0]
        y_start = src[2]
        y_end = dst[1]
        draw.line([(x_mid, y_start), (x_mid, y_end)], fill=(79, 70, 229), width=2)
        edge_label = str(edge.get("label") or "").strip()[:30]
        if edge_label:
            draw.text((x_mid + 8, (y_start + y_end) // 2 - 6), edge_label, fill=(75, 85, 99))

    img.save(str(output_path), format="PNG")
    return output_path


def create_flashcards_database(
    client: Any,
    parent_page_id: str,
    flashcards: List[Dict[str, Any]],
) -> Optional[str]:
    """Create a child Notion database for flashcards and populate each Q&A row."""
    if not flashcards:
        return None

    db = client.databases.create(
        parent={"type": "page_id", "page_id": parent_page_id},
        title=_rich_text("Flashcards"),
        properties={
            "Question": {"title": {}},
            "Answer": {"rich_text": {}},
        },
    )
    database_id = db["id"]

    for card in flashcards:
        client.pages.create(
            parent={"database_id": database_id},
            properties={
                "Question": {"title": _rich_text(card.get("question", ""))},
                "Answer": {"rich_text": _rich_text(card.get("answer", ""))},
            },
        )
    return database_id


def export_flowchart_image(
    client: Any,
    page_id: str,
    flowchart: Dict[str, Any],
    log_file: str = "",
) -> bool:
    """Render flowchart PNG and upload/attach it to the Notion page."""
    nodes = flowchart.get("nodes") or []
    if not nodes:
        return False

    with tempfile.TemporaryDirectory() as tmpdir:
        png_path = render_flowchart_png(flowchart, Path(tmpdir) / "flowchart.png")
        try:
            file_uploads = getattr(client, "file_uploads", None)
            if file_uploads is not None:
                upload = file_uploads.create(
                    filename="flowchart.png",
                    content_type="image/png",
                )
                with png_path.open("rb") as f:
                    file_uploads.send(file_upload_id=upload["id"], file=f)
                client.blocks.children.append(
                    block_id=page_id,
                    children=[
                        {
                            "object": "block",
                            "type": "image",
                            "image": {
                                "type": "file_upload",
                                "file_upload": {"id": upload["id"]},
                            },
                        }
                    ],
                )
                return True
        except Exception as exc:
            log_failure(log_file, "NotionFlowchartUploadError", str(exc))
            raise NotionServiceError(
                "Created Notion page, but failed to upload the flowchart image.",
                status_code=502,
            ) from exc

    return False


def export_note_to_notion(
    note: Dict[str, Any],
    notion_token: str,
    parent_page_id: str,
    log_file: str = "",
    client_factory: Any = None,
) -> Dict[str, Any]:
    """Export a note's outline, flashcards database, and flowchart image to Notion."""
    if not notion_token or not parent_page_id:
        raise NotionServiceError(
            "Notion export is not configured. Provide NOTION_TOKEN and NOTION_PARENT_PAGE_ID.",
            status_code=400,
        )

    try:
        if client_factory is not None:
            client = client_factory(notion_token)
        else:
            from notion_client import Client

            client = Client(auth=notion_token, notion_version="2022-06-28")
    except Exception as exc:
        log_failure(log_file, "NotionClientInitError", str(exc))
        raise NotionServiceError("Could not initialize Notion client.", status_code=500) from exc

    structured = note.get("structured_json") or {}
    title = structured.get("title") or f"Note #{note.get('id')}"
    blocks = build_outline_blocks(structured)

    try:
        created_page = client.pages.create(
            parent={"type": "page_id", "page_id": parent_page_id},
            properties={"title": {"title": _rich_text(title)}},
            children=blocks[:100],
        )
        page_id = created_page["id"]
        page_url = created_page.get("url", "")
    except Exception as exc:
        log_failure(log_file, "NotionPageCreateError", str(exc))
        raise NotionServiceError(
            "Failed to create Notion page. Check your integration token and shared target page.",
            status_code=502,
        ) from exc

    flashcards = note.get("flashcards") or structured.get("flashcards") or []
    try:
        database_id = create_flashcards_database(client, page_id, flashcards)
    except Exception as exc:
        log_failure(log_file, "NotionFlashcardsDBError", str(exc))
        raise NotionServiceError(
            "Created Notion page, but failed to export flashcards database.",
            status_code=502,
        ) from exc

    flowchart = structured.get("flowchart") or {}
    flowchart_exported = export_flowchart_image(client, page_id, flowchart, log_file=log_file)

    return {
        "page_id": page_id,
        "page_url": page_url,
        "database_id": database_id,
        "flashcards_exported": len(flashcards) if database_id else 0,
        "flowchart_exported": flowchart_exported,
    }
