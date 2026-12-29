import { Suspense, lazy, useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import FlashcardDeck from "../components/FlashcardDeck";
import NotionExportButton from "../components/NotionExportButton";
import OutlineView from "../components/OutlineView";
import { useNote } from "../hooks/useNote";
import { useUserProfile } from "../hooks/useUserProfile";
import { getTemplateForNote } from "../utils/templateMapping";

const FlowchartView = lazy(() => import("../components/FlowchartView"));

export default function NoteView() {
  const { noteId } = useParams();
  const location = useLocation();
  const { role, readingLevel } = useUserProfile();
  const {
    currentNote,
    simplifiedOutline,
    setSimplifiedOutline,
    fetchNoteById,
    runSimplify,
    loading,
    error,
  } = useNote();

  const defaultTab = role === "teacher" ? "outline" : "flashcards";
  const [activeTab, setActiveTab] = useState(defaultTab);
  const [flowchartAnimated, setFlowchartAnimated] = useState(false);

  const shouldDiscoverFlowchart = Boolean(location.state?.justScanned) && !flowchartAnimated;

  useEffect(() => {
    setActiveTab(role === "teacher" ? "outline" : "flashcards");
  }, [role]);

  useEffect(() => {
    if (noteId && String(currentNote?.id) !== String(noteId)) {
      fetchNoteById(noteId).catch(() => {});
    }
  }, [noteId, currentNote?.id, fetchNoteById]);

  useEffect(() => {
    if (activeTab === "flowchart" && !flowchartAnimated) {
      const timer = setTimeout(() => setFlowchartAnimated(true), 1400);
      return () => clearTimeout(timer);
    }
    return undefined;
  }, [activeTab, flowchartAnimated]);

  if (loading && !currentNote) {
    return (
      <div className="alert-info" role="status" style={{ display: "flex", alignItems: "center", gap: "0.7rem" }}>
        <span className="spinner" aria-hidden="true" />
        <span>Loading note...</span>
      </div>
    );
  }

  if (error && !currentNote) {
    return (
      <div>
        <div className="alert-error" role="alert" style={{ marginBottom: "1rem" }}>
          {error}
        </div>
        <Link to="/history" className="btn btn-secondary">
          Back to history
        </Link>
      </div>
    );
  }

  if (!currentNote) {
    return (
      <div className="alert-info">
        <p style={{ margin: "0 0 0.75rem" }}>No note selected.</p>
        <Link to="/" className="btn btn-primary">
          Upload a note
        </Link>
      </div>
    );
  }

  const structured = currentNote.structured_json || {};
  const title = structured.title || `Note #${currentNote.id}`;
  const templateConfig = getTemplateForNote(
    currentNote.category,
    structured.recommended_template
  );
  const flashcards = currentNote.flashcards?.length
    ? currentNote.flashcards
    : structured.flashcards || [];
  const outlineCount = (structured.outline || []).length;
  const nodeCount = (structured.flowchart?.nodes || []).length;

  const tabs =
    role === "teacher"
      ? [
          { id: "outline", label: "Outline", count: outlineCount },
          { id: "flowchart", label: "Flowchart", count: nodeCount },
          { id: "flashcards", label: "Flashcards", count: flashcards.length },
        ]
      : [
          { id: "flashcards", label: "Flashcards", count: flashcards.length },
          { id: "flowchart", label: "Flowchart", count: nodeCount },
          { id: "outline", label: "Outline", count: outlineCount },
        ];

  const handleSimplify = async (targetLevel) => {
    const sourceOutline = structured.outline || [];
    if (sourceOutline.length === 0) return;
    try {
      await runSimplify(sourceOutline, targetLevel);
    } catch {
      // Error surfaced via NoteContext
    }
  };

  const printableOutline =
    simplifiedOutline?.simplified_outline || structured.outline || [];

  return (
    <div>
      <div className="no-print" style={{ marginBottom: "0.75rem" }}>
        <Link to="/history" className="btn btn-ghost btn-sm" style={{ paddingLeft: 0 }}>
          ← All notes
        </Link>
      </div>

      <header className="binder-header">
        <div style={{ flex: "1 1 20rem" }}>
          <div style={{ display: "flex", gap: "0.45rem", flexWrap: "wrap", marginBottom: "0.35rem" }}>
            <span className="tag tag-highlight">{templateConfig.label}</span>
            {currentNote.category && (
              <span className="tag tag-muted">
                {currentNote.category.replace(/_/g, " ")}
              </span>
            )}
            {structured.target_audience && (
              <span className="tag tag-secondary">{structured.target_audience}</span>
            )}
          </div>
          <h1 className="note-title">{title}</h1>
          <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--color-text-muted)" }}>
            Template: {templateConfig.templateId}
            {currentNote.created_at ? ` · ${currentNote.created_at}` : ""}
          </p>
        </div>

        <div
          className="no-print"
          style={{ display: "flex", gap: "0.5rem", alignItems: "flex-start", flexWrap: "wrap" }}
        >
          {role === "teacher" && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => window.print()}
            >
              Print / Save PDF
            </button>
          )}
          <NotionExportButton noteId={currentNote.id} />
        </div>
      </header>

      {error && (
        <div className="alert-error no-print" role="alert" style={{ marginTop: "1rem" }}>
          {error}
        </div>
      )}

      <div className="folder-tabs no-print" role="tablist" aria-label="Note formats">
        {tabs.map((tab) => {
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              className="folder-tab"
              onClick={() => setActiveTab(tab.id)}
            >
              <span>{tab.label}</span>
              {tab.count > 0 && <span className="tab-count">{tab.count}</span>}
            </button>
          );
        })}
      </div>

      <div className="no-print">
        {activeTab === "outline" && (
          <OutlineView
            outline={structured.outline}
            simplifiedResult={simplifiedOutline}
            readingLevel={readingLevel}
            templateConfig={templateConfig}
            onSimplify={handleSimplify}
            onResetSimplified={() => setSimplifiedOutline(null)}
            simplifying={loading}
          />
        )}

        {activeTab === "flowchart" && (
          <Suspense
            fallback={
              <div className="drafting-mat" role="status">
                Loading flowchart...
              </div>
            }
          >
            <FlowchartView
              flowchart={structured.flowchart}
              theme={role}
              animateDiscovery={shouldDiscoverFlowchart || !flowchartAnimated}
            />
          </Suspense>
        )}

        {activeTab === "flashcards" && <FlashcardDeck flashcards={flashcards} />}
      </div>

      {/* Printable Teacher Handout / PDF view */}
      <section className="print-only" aria-label="Printable handout" style={{ marginTop: "1.25rem" }}>
        <h2>Outline</h2>
        <ol style={{ paddingLeft: "1.25rem" }}>
          {printableOutline.map((section, idx) => (
            <li key={`${section.heading}-${idx}`} style={{ marginBottom: "0.75rem" }}>
              <strong>{section.heading}</strong>
              {Array.isArray(section.points) && (
                <ul>
                  {section.points.map((pt, pIdx) => (
                    <li key={pIdx}>{pt}</li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ol>

        {flashcards.length > 0 && (
          <>
            <h2>Review questions</h2>
            <ol style={{ paddingLeft: "1.25rem" }}>
              {flashcards.map((card, cIdx) => (
                <li key={cIdx} style={{ marginBottom: "0.5rem" }}>
                  <div>
                    <strong>Q:</strong> {card.question}
                  </div>
                  <div>
                    <strong>A:</strong> {card.answer}
                  </div>
                </li>
              ))}
            </ol>
          </>
        )}
      </section>

      <details className="raw-disclosure no-print">
        <summary style={{ cursor: "pointer", fontWeight: 600, fontSize: "0.92rem" }}>
          Raw extracted text
        </summary>
        <pre
          style={{
            marginTop: "0.75rem",
            whiteSpace: "pre-wrap",
            fontFamily: "inherit",
            fontSize: "0.9rem",
            color: "var(--color-text-muted)",
          }}
        >
          {currentNote.raw_text}
        </pre>
      </details>
    </div>
  );
}
