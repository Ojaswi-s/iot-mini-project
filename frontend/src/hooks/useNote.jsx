import { createContext, useCallback, useContext, useState } from "react";
import PropTypes from "prop-types";
import {
  getNote,
  getNotes,
  scanImage,
  simplifyOutline,
  structureText,
} from "../api";
import { useApiCall } from "./useApiCall";

const NoteContext = createContext(null);

export function NoteProvider({ children }) {
  const [currentNote, setCurrentNote] = useState(null);
  const [notesHistory, setNotesHistory] = useState([]);
  const [simplifiedOutline, setSimplifiedOutline] = useState(null);
  const { execute, loading, error, setError } = useApiCall();

  const fetchNoteById = useCallback(
    async (noteId) => {
      const note = await execute(getNote, noteId);
      setCurrentNote(note);
      setSimplifiedOutline(null);
      return note;
    },
    [execute]
  );

  const fetchAllNotes = useCallback(async () => {
    const list = await execute(getNotes);
    setNotesHistory(Array.isArray(list) ? list : []);
    return list;
  }, [execute]);

  const scanAndStructureNote = useCallback(
    async (file, overrideText = null) => {
      let rawText = overrideText;
      let noteId = null;

      if (file) {
        const scanned = await execute(scanImage, file);
        rawText = overrideText?.trim() ? overrideText : scanned.raw_text;
        noteId = scanned.note_id;
      }

      if (!rawText || !rawText.trim()) {
        throw new Error("No text was extracted or provided to structure.");
      }

      const structured = await execute(structureText, rawText, noteId);
      const fullNote = await execute(getNote, structured.note_id);
      setCurrentNote(fullNote);
      setSimplifiedOutline(null);
      return fullNote;
    },
    [execute]
  );

  const runSimplify = useCallback(
    async (outline, readingLevel) => {
      const result = await execute(simplifyOutline, outline, readingLevel);
      setSimplifiedOutline(result);
      return result;
    },
    [execute]
  );

  return (
    <NoteContext.Provider
      value={{
        currentNote,
        setCurrentNote,
        notesHistory,
        simplifiedOutline,
        setSimplifiedOutline,
        loading,
        error,
        setError,
        fetchNoteById,
        fetchAllNotes,
        scanAndStructureNote,
        runSimplify,
      }}
    >
      {children}
    </NoteContext.Provider>
  );
}

NoteProvider.propTypes = {
  children: PropTypes.node.isRequired,
};

export function useNote() {
  const ctx = useContext(NoteContext);
  if (!ctx) {
    throw new Error("useNote must be used within a NoteProvider.");
  }
  return ctx;
}
