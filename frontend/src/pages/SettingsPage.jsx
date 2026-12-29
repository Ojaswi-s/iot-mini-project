import { useUserProfile } from "../hooks/useUserProfile";

const READING_LEVELS = [
  { value: "elementary", label: "Elementary" },
  { value: "middle_school", label: "Middle school" },
  { value: "high_school", label: "High school" },
  { value: "college", label: "College" },
  { value: "simple", label: "Simple" },
  { value: "standard", label: "Standard" },
];

export default function SettingsPage() {
  const { role, readingLevel, setRole, setReadingLevel } = useUserProfile();

  return (
    <div style={{ maxWidth: "52rem" }}>
      <header style={{ paddingBottom: "1rem", borderBottom: "1.5px solid var(--color-border-strong)" }}>
        <h1 style={{ margin: "0 0 0.25rem", fontSize: "clamp(1.7rem, 3.5vw, 2.25rem)" }}>
          Preferences
        </h1>
        <p style={{ margin: 0, color: "var(--color-text-muted)" }}>
          Choose how the studio adapts for casual studying versus formal handouts.
        </p>
      </header>

      <section aria-labelledby="mode-heading" style={{ marginTop: "1.75rem" }}>
        <h2 id="mode-heading" style={{ fontSize: "1.2rem", marginBottom: "0.25rem" }}>
          Workspace theme
        </h2>
        <div className="specimen-grid">
          <button
            type="button"
            className={`specimen-option${role === "student" ? " is-selected" : ""}`}
            onClick={() => setRole("student")}
            aria-pressed={role === "student"}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong style={{ fontFamily: "var(--font-display)", fontSize: "1.2rem" }}>
                Student notebook
              </strong>
              {role === "student" && <span className="tag tag-highlight">Active</span>}
            </div>
            <div className="swatch-row" aria-hidden="true">
              <span className="swatch swatch-student-bg" />
              <span className="swatch swatch-student-accent" />
              <span className="swatch swatch-student-highlight" />
              <span className="swatch swatch-student-secondary" />
            </div>
            <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--color-text-muted)" }}>
              Mint-tinted paper, cobalt &amp; marigold marker highlights, tactile ink borders,
              and flashcards-first layout for active recall.
            </p>
          </button>

          <button
            type="button"
            className={`specimen-option${role === "teacher" ? " is-selected" : ""}`}
            onClick={() => setRole("teacher")}
            aria-pressed={role === "teacher"}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <strong style={{ fontFamily: "var(--font-display)", fontSize: "1.2rem" }}>
                Teacher folio
              </strong>
              {role === "teacher" && <span className="tag tag-secondary">Active</span>}
            </div>
            <div className="swatch-row" aria-hidden="true">
              <span className="swatch swatch-teacher-bg" />
              <span className="swatch swatch-teacher-accent" />
              <span className="swatch swatch-teacher-border" />
              <span className="swatch swatch-teacher-secondary" />
            </div>
            <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--color-text-muted)" }}>
              Cool archival slate, Prussian blue rules, restrained corners, and outline-first
              layout prepared for clean printing &amp; PDF handouts.
            </p>
          </button>
        </div>
      </section>

      <section
        aria-labelledby="reading-level-heading"
        style={{ marginTop: "2.25rem", paddingTop: "1.5rem", borderTop: "1px solid var(--color-border)" }}
      >
        <h2 id="reading-level-heading" style={{ fontSize: "1.2rem", marginBottom: "0.5rem" }}>
          Default reading level
        </h2>
        <div style={{ maxWidth: "22rem" }}>
          <label htmlFor="reading-level-select" className="field-label">
            Pre-selected when clicking Simplify on an outline
          </label>
          <select
            id="reading-level-select"
            className="field-select"
            value={readingLevel}
            onChange={(e) => setReadingLevel(e.target.value)}
          >
            {READING_LEVELS.map((lvl) => (
              <option key={lvl.value} value={lvl.value}>
                {lvl.label}
              </option>
            ))}
          </select>
        </div>
      </section>
    </div>
  );
}
