import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useNote } from "../hooks/useNote";

export default function HistoryPage() {
  const { notesHistory, fetchAllNotes, loading, error } = useNote();
  const [query, setQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");

  useEffect(() => {
    fetchAllNotes().catch(() => {});
  }, [fetchAllNotes]);

  const categories = useMemo(() => {
    const unique = new Set(notesHistory.map((n) => n.category).filter(Boolean));
    return ["all", ...Array.from(unique)];
  }, [notesHistory]);

  const filteredNotes = useMemo(() => {
    const q = query.trim().toLowerCase();
    return notesHistory.filter((note) => {
      const matchesCat = categoryFilter === "all" || note.category === categoryFilter;
      if (!matchesCat) return false;
      if (!q) return true;
      const title = (note.structured_json?.title || "").toLowerCase();
      const raw = (note.raw_text || "").toLowerCase();
      return title.includes(q) || raw.includes(q);
    });
  }, [notesHistory, query, categoryFilter]);

  return (
    <div>
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          flexWrap: "wrap",
          gap: "1rem",
          paddingBottom: "1rem",
        }}
      >
        <div>
          <h1 style={{ margin: "0 0 0.25rem", fontSize: "clamp(1.7rem, 3.5vw, 2.25rem)" }}>
            Notes index
          </h1>
          <p style={{ margin: 0, color: "var(--color-text-muted)" }}>
            Every scanned page and structured handout saved in your library.
          </p>
        </div>
        <Link to="/" className="btn btn-primary">
          + New scan
        </Link>
      </header>

      {notesHistory.length > 0 && (
        <div className="ledger-controls">
          <input
            type="search"
            aria-label="Search saved notes"
            className="field-input"
            placeholder="Search by title or text..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            style={{ flex: "1 1 16rem", maxWidth: "28rem" }}
          />
          <select
            aria-label="Filter by category"
            className="field-select"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            style={{ width: "auto", minWidth: "11rem" }}
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat === "all" ? "All categories" : cat.replace(/_/g, " ")}
              </option>
            ))}
          </select>
        </div>
      )}

      {error && (
        <div className="alert-error" role="alert" style={{ marginTop: "1rem" }}>
          {error}
        </div>
      )}

      {loading && notesHistory.length === 0 ? (
        <div className="alert-info" role="status" style={{ marginTop: "1rem", display: "flex", alignItems: "center", gap: "0.65rem" }}>
          <span className="spinner" aria-hidden="true" />
          <span>Loading saved notes...</span>
        </div>
      ) : notesHistory.length === 0 ? (
        <div className="alert-info" style={{ marginTop: "1.25rem" }}>
          <p style={{ margin: "0 0 0.75rem" }}>
            No notes yet. Scan a handwritten page or paste lecture notes to get started.
          </p>
          <Link to="/" className="btn btn-primary btn-sm">
            Upload your first note
          </Link>
        </div>
      ) : filteredNotes.length === 0 ? (
        <div className="alert-info" style={{ marginTop: "1.25rem" }}>
          No notes match your search or category filter.
        </div>
      ) : (
        <ul className="ledger-list">
          {filteredNotes.map((note) => {
            const title = note.structured_json?.title || `Note #${note.id}`;
            const snippet = note.raw_text?.slice(0, 125) || "";
            const cardCount = note.structured_json?.flashcards?.length || 0;
            const dateLabel = note.created_at
              ? String(note.created_at).slice(0, 10)
              : `#${note.id}`;
            return (
              <li key={note.id} className="ledger-row">
                <span className="ledger-date">{dateLabel}</span>
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap", marginBottom: "0.2rem" }}>
                    <h2 style={{ margin: 0, fontSize: "1.15rem" }}>{title}</h2>
                    {note.category && (
                      <span className="tag tag-highlight">
                        {note.category.replace(/_/g, " ")}
                      </span>
                    )}
                    {cardCount > 0 && (
                      <span className="tag tag-muted">{cardCount} cards</span>
                    )}
                  </div>
                  <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--color-text-muted)" }}>
                    {snippet}
                    {note.raw_text?.length > 125 ? "…" : ""}
                  </p>
                </div>
                <Link
                  to={`/notes/${note.id}`}
                  className="btn btn-secondary btn-sm"
                  aria-label={`Open ${title}`}
                >
                  Open →
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
