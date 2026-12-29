import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useNote } from "../hooks/useNote";

const PI_POLL_INTERVAL_MS = 2000;
const PI_POLL_TIMEOUT_SECONDS = 60;

export default function UploadPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [manualText, setManualText] = useState("");
  const [piCapturing, setPiCapturing] = useState(false);
  const [piSecondsLeft, setPiSecondsLeft] = useState(0);
  const [piNotice, setPiNotice] = useState(null);
  const piCancelRef = useRef(false);
  const piCountdownRef = useRef(null);
  const piSleepCancelRef = useRef(null);
  const { scanAndStructureNote, fetchAllNotes, loading, error, setError } = useNote();
  const navigate = useNavigate();

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl(null);
      return undefined;
    }
    const url = URL.createObjectURL(selectedFile);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [selectedFile]);

  useEffect(() => {
    return () => {
      piCancelRef.current = true;
      if (piCountdownRef.current) {
        clearInterval(piCountdownRef.current);
        piCountdownRef.current = null;
      }
      if (piSleepCancelRef.current) {
        piSleepCancelRef.current();
        piSleepCancelRef.current = null;
      }
    };
  }, []);

  const stopPiTimers = () => {
    if (piCountdownRef.current) {
      clearInterval(piCountdownRef.current);
      piCountdownRef.current = null;
    }
    if (piSleepCancelRef.current) {
      piSleepCancelRef.current();
      piSleepCancelRef.current = null;
    }
  };

  const sleepWithCancel = (ms) =>
    new Promise((resolve) => {
      const timer = setTimeout(() => {
        piSleepCancelRef.current = null;
        resolve();
      }, ms);
      piSleepCancelRef.current = () => {
        clearTimeout(timer);
        piSleepCancelRef.current = null;
        resolve();
      };
    });

  const handleCancelPiScan = () => {
    piCancelRef.current = true;
    stopPiTimers();
    setPiCapturing(false);
    setPiSecondsLeft(0);
    setPiNotice("Pi camera scan canceled.");
  };

  const handleFilePick = (file) => {
    if (!file) return;
    setError(null);
    setPiNotice(null);
    setSelectedFile(file);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    setDragActive(false);
    const droppedFile = event.dataTransfer?.files?.[0];
    if (droppedFile) handleFilePick(droppedFile);
  };

  const handlePiCameraScan = async () => {
    setError(null);
    setPiNotice(null);
    piCancelRef.current = false;
    setPiCapturing(true);
    setPiSecondsLeft(PI_POLL_TIMEOUT_SECONDS);

    const deadline = Date.now() + PI_POLL_TIMEOUT_SECONDS * 1000;
    piCountdownRef.current = setInterval(() => {
      const remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      setPiSecondsLeft(remaining);
    }, 1000);

    try {
      const before = await fetchAllNotes();
      if (piCancelRef.current) return;
      const beforeIds = new Set((before || []).map((n) => n.id));

      while (!piCancelRef.current && Date.now() < deadline) {
        const waitMs = Math.min(PI_POLL_INTERVAL_MS, Math.max(0, deadline - Date.now()));
        if (waitMs > 0) {
          await sleepWithCancel(waitMs);
        }
        if (piCancelRef.current) return;

        const after = await fetchAllNotes();
        if (piCancelRef.current) return;

        const newest = (after || []).find((n) => !beforeIds.has(n.id));
        if (newest) {
          navigate(`/notes/${newest.id}`);
          return;
        }
      }

      if (!piCancelRef.current) {
        setPiNotice(
          `No Raspberry Pi upload detected within ${PI_POLL_TIMEOUT_SECONDS} seconds. Run capture.py on your Pi pointing to /api/v1/scan, or upload a photo on the right.`
        );
      }
    } catch {
      if (!piCancelRef.current) {
        setPiNotice("Could not reach the backend to check for a Pi scan.");
      }
    } finally {
      stopPiTimers();
      setPiCapturing(false);
      setPiSecondsLeft(0);
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);
    setPiNotice(null);

    if (!selectedFile && !manualText.trim()) {
      setError("Upload a note image or paste raw note text to continue.");
      return;
    }

    try {
      const note = await scanAndStructureNote(selectedFile, manualText);
      navigate(`/notes/${note.id}`, { state: { justScanned: true } });
    } catch {
      // Error surfaced via NoteContext
    }
  };

  return (
    <div className="desk-spread">
      <div>
        <span className="tag tag-highlight">Notebook &amp; Handout Studio</span>
        <h1 className="editorial-title">
          From handwritten page to study kit or handout.
        </h1>
        <p className="editorial-lead">
          Capture a page with your Raspberry Pi camera, drop in a photo, or paste
          raw text. We extract it, classify the document type, and build an
          outline, concept flowchart, and flashcards.
        </p>

        <ol className="flow-steps" aria-label="Workflow steps">
          <li className="flow-step">
            <span className="flow-step-num">1</span>
            <span>
              <strong>Capture or upload</strong> a notebook photo (deskewed and
              read via OCR)
            </span>
          </li>
          <li className="flow-step">
            <span className="flow-step-num">2</span>
            <span>
              <strong>Structure automatically</strong> into an outline,
              connections, and Q&amp;A cards
            </span>
          </li>
          <li className="flow-step">
            <span className="flow-step-num">3</span>
            <span>
              <strong>Study or distribute</strong> in Student or Teacher mode,
              print PDF, or export to Notion
            </span>
          </li>
        </ol>

        <div style={{ display: "grid", gap: "0.75rem", maxWidth: "24rem" }}>
          <button
            type="button"
            className={`btn btn-shutter${piCapturing ? " is-capturing" : ""}`}
            onClick={handlePiCameraScan}
            disabled={piCapturing || loading}
            aria-busy={piCapturing}
          >
            <span className="shutter-lens" aria-hidden="true">
              <span className="shutter-core" />
            </span>
            <span>
              {piCapturing
                ? `Listening for Pi Camera (${piSecondsLeft}s)...`
                : "Scan from Pi Camera"}
            </span>
          </button>

          {piCapturing && (
            <div
              className="alert-info"
              role="status"
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: "0.75rem",
              }}
            >
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
                <span className="spinner" aria-hidden="true" />
                <span>Waiting for Raspberry Pi upload... {piSecondsLeft}s left</span>
              </span>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleCancelPiScan}
              >
                Cancel
              </button>
            </div>
          )}

          {piNotice && (
            <div className="alert-info" role="status">
              {piNotice}
            </div>
          )}
        </div>
      </div>

      <form className="composer-sheet" onSubmit={handleSubmit} aria-label="Upload or paste notes">
        {error && (
          <div className="alert-error" role="alert">
            {error}
          </div>
        )}

        <div>
          <label htmlFor="note-image-input" className="field-label">
            Page photo
          </label>
          {!selectedFile ? (
            <div
              className={`dropzone${dragActive ? " dropzone-active" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
            >
              <p style={{ margin: "0 0 0.25rem", fontWeight: 700 }}>
                Drop an image here, or click to choose a file
              </p>
              <p style={{ margin: 0, fontSize: "0.85rem", color: "var(--color-text-muted)" }}>
                PNG, JPG, WEBP, BMP, or TIFF
              </p>
              <input
                id="note-image-input"
                className="dropzone-input"
                type="file"
                accept="image/png,image/jpeg,image/webp,image/bmp,image/tiff"
                onChange={(e) => handleFilePick(e.target.files?.[0] || null)}
                disabled={loading}
              />
            </div>
          ) : (
            <div className="preview-strip">
              {previewUrl && (
                <img src={previewUrl} alt="Selected note preview" className="preview-thumb" />
              )}
              <div style={{ flex: 1, minWidth: "10rem" }}>
                <p style={{ margin: 0, fontWeight: 600, fontSize: "0.92rem" }}>
                  {selectedFile.name}
                </p>
                <p style={{ margin: "0.15rem 0 0", fontSize: "0.8rem", color: "var(--color-text-muted)" }}>
                  {(selectedFile.size / 1024).toFixed(1)} KB ready for OCR
                </p>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setSelectedFile(null)}
                disabled={loading}
              >
                Clear
              </button>
            </div>
          )}
        </div>

        <div>
          <label htmlFor="manual-text-input" className="field-label">
            Raw notes or OCR correction{" "}
            <span style={{ fontWeight: 400, color: "var(--color-text-muted)" }}>
              (optional)
            </span>
          </label>
          <textarea
            id="manual-text-input"
            className="field-textarea"
            value={manualText}
            onChange={(e) => setManualText(e.target.value)}
            placeholder="Paste lecture notes directly, or fix any words from a scan..."
            disabled={loading}
          />
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "0.9rem", flexWrap: "wrap" }}>
          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading && <span className="spinner" aria-hidden="true" />}
            <span>{loading ? "Processing notes..." : "Digitize & structure"}</span>
          </button>
          {loading && (
            <span role="status" style={{ fontSize: "0.86rem", color: "var(--color-text-muted)" }}>
              Reading text and building your study kit...
            </span>
          )}
        </div>
      </form>
    </div>
  );
}
