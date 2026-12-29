import { useState } from "react";
import PropTypes from "prop-types";
import { exportToNotion } from "../api";
import { useApiCall } from "../hooks/useApiCall";

export default function NotionExportButton({ noteId }) {
  const { execute, loading, error } = useApiCall();
  const [exportResult, setExportResult] = useState(null);

  const handleExport = async () => {
    setExportResult(null);
    try {
      const data = await execute(exportToNotion, noteId);
      setExportResult(data || { exported: true });
    } catch {
      // Error state is handled gracefully by useApiCall without breaking NoteView
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: "0.375rem" }}>
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        onClick={handleExport}
        disabled={loading}
      >
        {loading && <span className="spinner" aria-hidden="true" />}
        <span>{loading ? "Exporting..." : "Export to Notion"}</span>
      </button>
      {error && (
        <span role="status" style={{ fontSize: "0.78rem", color: "var(--color-error-text)" }}>
          {error}
        </span>
      )}
      {exportResult && (
        <span role="status" style={{ fontSize: "0.78rem", color: "var(--color-success-text)" }}>
          Exported to Notion
          {exportResult.page_url ? (
            <>
              {" "}
              (
              <a
                href={exportResult.page_url}
                target="_blank"
                rel="noopener noreferrer"
              >
                Open page
              </a>
              )
            </>
          ) : (
            "."
          )}
        </span>
      )}
    </div>
  );
}

NotionExportButton.propTypes = {
  noteId: PropTypes.number.isRequired,
};
