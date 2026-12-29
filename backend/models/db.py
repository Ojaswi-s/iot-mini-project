import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with row factory and foreign keys enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    """Initialize SQLite database tables matching the Backend Guidelines schema."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_db_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_path TEXT,
                raw_text TEXT NOT NULL,
                structured_json TEXT,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL DEFAULT 'student',
                reading_level TEXT NOT NULL DEFAULT 'standard'
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                note_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                FOREIGN KEY (note_id) REFERENCES notes (id) ON DELETE CASCADE
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def create_note(
    db_path: str,
    raw_text: str,
    image_path: Optional[str] = None,
    structured_json: Optional[Dict[str, Any]] = None,
    category: Optional[str] = None,
) -> int:
    """Insert a new note row and return its generated ID."""
    serialized = json.dumps(structured_json) if structured_json is not None else None
    conn = get_db_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO notes (image_path, raw_text, structured_json, category)
            VALUES (?, ?, ?, ?)
            """,
            (image_path, raw_text, serialized, category),
        )
        conn.commit()
        return int(cursor.lastrowid)
    finally:
        conn.close()


def update_note_structure(
    db_path: str,
    note_id: int,
    structured_json: Dict[str, Any],
    category: Optional[str] = None,
) -> bool:
    """Update structured_json and category for an existing note. Returns True if found."""
    serialized = json.dumps(structured_json)
    conn = get_db_connection(db_path)
    try:
        cursor = conn.execute(
            """
            UPDATE notes
            SET structured_json = ?, category = ?
            WHERE id = ?
            """,
            (serialized, category, note_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def replace_flashcards(
    db_path: str,
    note_id: int,
    flashcards: List[Dict[str, str]],
) -> None:
    """Replace all flashcards associated with a note."""
    conn = get_db_connection(db_path)
    try:
        conn.execute("DELETE FROM flashcards WHERE note_id = ?", (note_id,))
        for card in flashcards:
            conn.execute(
                "INSERT INTO flashcards (note_id, question, answer) VALUES (?, ?, ?)",
                (note_id, card["question"], card["answer"]),
            )
        conn.commit()
    finally:
        conn.close()


def _serialize_note_row(row: sqlite3.Row) -> Dict[str, Any]:
    """Convert a SQLite note row into a JSON-serializable dict."""
    structured = None
    if row["structured_json"]:
        try:
            structured = json.loads(row["structured_json"])
        except json.JSONDecodeError:
            structured = None
    return {
        "id": row["id"],
        "image_path": row["image_path"],
        "raw_text": row["raw_text"],
        "structured_json": structured,
        "category": row["category"],
        "created_at": row["created_at"],
    }


def list_notes(db_path: str) -> List[Dict[str, Any]]:
    """Return all saved notes ordered newest-first."""
    conn = get_db_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, image_path, raw_text, structured_json, category, created_at
            FROM notes
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()
        return [_serialize_note_row(r) for r in rows]
    finally:
        conn.close()


def get_note_by_id(db_path: str, note_id: int) -> Optional[Dict[str, Any]]:
    """Return one note's full structured content and flashcards, or None if missing."""
    conn = get_db_connection(db_path)
    try:
        row = conn.execute(
            """
            SELECT id, image_path, raw_text, structured_json, category, created_at
            FROM notes
            WHERE id = ?
            """,
            (note_id,),
        ).fetchone()
        if row is None:
            return None

        note = _serialize_note_row(row)
        card_rows = conn.execute(
            "SELECT id, question, answer FROM flashcards WHERE note_id = ? ORDER BY id ASC",
            (note_id,),
        ).fetchall()
        note["flashcards"] = [
            {"id": c["id"], "question": c["question"], "answer": c["answer"]}
            for c in card_rows
        ]
        return note
    finally:
        conn.close()
