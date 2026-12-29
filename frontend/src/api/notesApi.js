const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(`Server returned an unexpected response (${response.status}).`);
  }

  if (!response.ok || payload?.error) {
    throw new Error(payload?.error || `Request failed with status ${response.status}.`);
  }

  return payload.data;
}

export function scanImage(file) {
  const formData = new FormData();
  formData.append("image", file);
  return request("/scan", {
    method: "POST",
    body: formData,
  });
}

export function structureText(rawText, noteId = null) {
  return request("/structure", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(noteId ? { raw_text: rawText, note_id: noteId } : { raw_text: rawText }),
  });
}

export function simplifyOutline(outline, readingLevel) {
  return request("/simplify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ outline, reading_level: readingLevel }),
  });
}

export function getNotes() {
  return request("/notes", { method: "GET" });
}

export function getNote(noteId) {
  return request(`/notes/${noteId}`, { method: "GET" });
}

export function exportToNotion(noteId, options = {}) {
  return request(`/notes/${noteId}/export-notion`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(options),
  });
}
