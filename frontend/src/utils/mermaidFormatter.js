function sanitizeId(rawId, fallback) {
  const cleaned = String(rawId || fallback).replace(/[^a-zA-Z0-9_]/g, "_");
  return cleaned || fallback;
}

function escapeLabel(label) {
  return String(label || "")
    .replace(/"/g, "'")
    .replace(/[\r\n]+/g, " ")
    .trim();
}

export function buildMermaidFlowchart(flowchart) {
  const nodes = Array.isArray(flowchart?.nodes) ? flowchart.nodes : [];
  const edges = Array.isArray(flowchart?.edges) ? flowchart.edges : [];

  if (nodes.length === 0) {
    return 'flowchart TD\n  empty["No flowchart nodes available"]';
  }

  const lines = ["flowchart TD"];
  const idMap = new Map();

  nodes.forEach((node, idx) => {
    const safeId = sanitizeId(node.id, `node_${idx}`);
    idMap.set(node.id, safeId);
    const label = escapeLabel(node.label || safeId);
    lines.push(`  ${safeId}["${label}"]`);
  });

  edges.forEach((edge) => {
    const fromId = idMap.get(edge.from) || sanitizeId(edge.from, "n0");
    const toId = idMap.get(edge.to) || sanitizeId(edge.to, "n1");
    const edgeLabel = escapeLabel(edge.label);
    if (edgeLabel) {
      lines.push(`  ${fromId} -->|"${edgeLabel}"| ${toId}`);
    } else {
      lines.push(`  ${fromId} --> ${toId}`);
    }
  });

  return lines.join("\n");
}
