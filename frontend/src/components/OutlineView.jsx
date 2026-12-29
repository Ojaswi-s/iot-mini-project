import { useEffect, useState } from "react";
import PropTypes from "prop-types";

const SIMPLIFY_LEVELS = [
  { value: "elementary", label: "Elementary" },
  { value: "middle_school", label: "Middle school" },
  { value: "high_school", label: "High school" },
  { value: "college", label: "College" },
  { value: "simple", label: "Simple" },
  { value: "standard", label: "Standard" },
];

const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];

export default function OutlineView({
  outline,
  simplifiedResult,
  readingLevel,
  templateConfig,
  onSimplify,
  onResetSimplified,
  simplifying,
}) {
  const [targetLevel, setTargetLevel] = useState(readingLevel);

  useEffect(() => {
    setTargetLevel(readingLevel);
  }, [readingLevel]);

  const activeOutline = simplifiedResult?.simplified_outline || outline || [];
  const isSimplified = Boolean(simplifiedResult?.simplified_outline);
  const isNumbered = templateConfig?.sectionStyle === "numbered";

  return (
    <section aria-label="Note outline" className="outline-sheet">
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "baseline",
          gap: "1rem",
          paddingBottom: "1rem",
          borderBottom: "1.5px solid var(--color-border-strong)",
          marginBottom: "0.5rem",
        }}
      >
        <div>
          <h2 style={{ margin: 0, fontSize: "1.35rem" }}>
            {isSimplified
              ? `Simplified outline (${simplifiedResult.reading_level.replace(/_/g, " ")})`
              : templateConfig?.label || "Structured outline"}
          </h2>
          {templateConfig?.description && !isSimplified && (
            <p style={{ margin: "0.2rem 0 0", fontSize: "0.88rem", color: "var(--color-text-muted)" }}>
              {templateConfig.description}
            </p>
          )}
        </div>

        <div
          className="no-print"
          style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}
        >
          <select
            id="simplify-level-select"
            aria-label="Reading level for simplification"
            className="field-select"
            value={targetLevel}
            onChange={(e) => setTargetLevel(e.target.value)}
            disabled={simplifying}
            style={{ width: "auto", padding: "0.45rem 0.7rem", fontSize: "0.86rem" }}
          >
            {SIMPLIFY_LEVELS.map((lvl) => (
              <option key={lvl.value} value={lvl.value}>
                {lvl.label}
              </option>
            ))}
          </select>

          {isSimplified && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={onResetSimplified}
            >
              Show original
            </button>
          )}
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => onSimplify(targetLevel)}
            disabled={simplifying || activeOutline.length === 0}
          >
            {simplifying && <span className="spinner" aria-hidden="true" />}
            <span>{simplifying ? "Simplifying..." : "Simplify"}</span>
          </button>
        </div>
      </div>

      {activeOutline.length === 0 ? (
        <div className="alert-info" style={{ marginTop: "1rem" }}>
          No outline sections available for this note.
        </div>
      ) : (
        <ol className="outline-list">
          {activeOutline.map((section, idx) => (
            <li key={`${section.heading}-${idx}`} className="outline-section">
              <div className="outline-heading-row">
                <span className="outline-marker">
                  {isNumbered ? `${idx + 1}.` : `${ROMAN[idx] || idx + 1}.`}
                </span>
                <h3 style={{ margin: 0, fontSize: "1.12rem" }}>
                  {section.heading}
                </h3>
              </div>

              {Array.isArray(section.points) && section.points.length > 0 && (
                <ul className="outline-points">
                  {section.points.map((pt, pIdx) => (
                    <li key={pIdx}>{pt}</li>
                  ))}
                </ul>
              )}

              {Array.isArray(section.subsections) && section.subsections.length > 0 && (
                <ul className="outline-subsections">
                  {section.subsections.map((sub, sIdx) => (
                    <li key={`${sub.heading}-${sIdx}`}>
                      <strong>{sub.heading}</strong>
                      {Array.isArray(sub.points) && (
                        <ul style={{ paddingLeft: "1.25rem", margin: "0.25rem 0 0" }}>
                          {sub.points.map((sp, spIdx) => (
                            <li key={spIdx}>{sp}</li>
                          ))}
                        </ul>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

OutlineView.propTypes = {
  outline: PropTypes.arrayOf(
    PropTypes.shape({
      heading: PropTypes.string.isRequired,
      points: PropTypes.arrayOf(PropTypes.string),
      subsections: PropTypes.arrayOf(
        PropTypes.shape({
          heading: PropTypes.string.isRequired,
          points: PropTypes.arrayOf(PropTypes.string),
        })
      ),
    })
  ),
  simplifiedResult: PropTypes.shape({
    reading_level: PropTypes.string,
    simplified_outline: PropTypes.array,
  }),
  readingLevel: PropTypes.string.isRequired,
  templateConfig: PropTypes.shape({
    templateId: PropTypes.string,
    label: PropTypes.string,
    sectionStyle: PropTypes.string,
    description: PropTypes.string,
  }),
  onSimplify: PropTypes.func.isRequired,
  onResetSimplified: PropTypes.func.isRequired,
  simplifying: PropTypes.bool,
};
