import { useEffect, useId, useRef, useState } from "react";
import PropTypes from "prop-types";
import mermaid from "mermaid";
import { buildMermaidFlowchart } from "../utils/mermaidFormatter";

export default function FlowchartView({ flowchart, theme, animateDiscovery = false }) {
  const [svgMarkup, setSvgMarkup] = useState("");
  const [renderError, setRenderError] = useState(null);
  const [discovering, setDiscovering] = useState(false);
  const containerRef = useRef(null);
  const uniqueId = useId().replace(/:/g, "_");

  useEffect(() => {
    let cancelled = false;

    async function renderDiagram() {
      setRenderError(null);
      try {
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: theme === "teacher" ? "neutral" : "default",
        });
        const definition = buildMermaidFlowchart(flowchart);
        const { svg } = await mermaid.render(`mermaid_${uniqueId}`, definition);
        if (!cancelled) {
          setSvgMarkup(svg);
          if (animateDiscovery) {
            setDiscovering(true);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setRenderError(err?.message || "Could not render concept flowchart.");
        }
      }
    }

    renderDiagram();
    return () => {
      cancelled = true;
    };
  }, [flowchart, theme, uniqueId, animateDiscovery]);

  // Apply staggered node delays and SVG stroke-dashoffset tracing once on discovery
  useEffect(() => {
    if (!discovering || !containerRef.current) return;
    const prefersReduced =
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      setDiscovering(false);
      return;
    }

    const nodes = containerRef.current.querySelectorAll(".node");
    nodes.forEach((node, idx) => {
      node.style.animationDelay = `${idx * 90}ms`;
    });

    const edges = containerRef.current.querySelectorAll("path.flowchart-link");
    edges.forEach((edge, idx) => {
      try {
        const length = edge.getTotalLength();
        edge.style.strokeDasharray = `${length}`;
        edge.style.strokeDashoffset = `${length}`;
        edge.style.animationDelay = `${160 + idx * 100}ms`;
      } catch {
        // Ignore SVG paths that do not support getTotalLength
      }
    });
  }, [svgMarkup, discovering]);

  const nodeCount = flowchart?.nodes?.length || 0;
  const edgeCount = flowchart?.edges?.length || 0;

  return (
    <section aria-label="Concept flowchart" className="drafting-mat">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "baseline",
          flexWrap: "wrap",
          gap: "0.75rem",
          marginBottom: "0.85rem",
        }}
      >
        <div>
          <h2 style={{ margin: 0, fontSize: "1.35rem" }}>Concept flowchart</h2>
          <p style={{ margin: "0.2rem 0 0", fontSize: "0.88rem", color: "var(--color-text-muted)" }}>
            Connections mapped across the main ideas in your note
          </p>
        </div>
        {nodeCount > 0 && (
          <div style={{ display: "flex", gap: "0.45rem" }}>
            <span className="tag tag-muted">{nodeCount} concepts</span>
            <span className="tag tag-muted">{edgeCount} connections</span>
          </div>
        )}
      </div>

      {renderError ? (
        <div className="alert-error" role="alert">
          {renderError}
        </div>
      ) : svgMarkup ? (
        <div
          ref={containerRef}
          className={`flowchart-canvas${discovering ? " is-discovering" : ""}`}
          dangerouslySetInnerHTML={{ __html: svgMarkup }}
        />
      ) : (
        <div className="alert-info" role="status" style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
          <span className="spinner" aria-hidden="true" />
          <span>Rendering concept map...</span>
        </div>
      )}
    </section>
  );
}

FlowchartView.propTypes = {
  flowchart: PropTypes.shape({
    nodes: PropTypes.arrayOf(
      PropTypes.shape({
        id: PropTypes.string.isRequired,
        label: PropTypes.string.isRequired,
        type: PropTypes.string,
      })
    ),
    edges: PropTypes.arrayOf(
      PropTypes.shape({
        from: PropTypes.string.isRequired,
        to: PropTypes.string.isRequired,
        label: PropTypes.string,
      })
    ),
  }),
  theme: PropTypes.oneOf(["student", "teacher"]).isRequired,
  animateDiscovery: PropTypes.bool,
};
