import { useState } from "react";
import PropTypes from "prop-types";
import Flashcard from "./Flashcard";

export default function FlashcardDeck({ flashcards }) {
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);

  const cards = Array.isArray(flashcards) ? flashcards : [];

  if (cards.length === 0) {
    return (
      <section aria-label="Flashcards" className="deck-wrapper">
        <div className="alert-info">No flashcards were generated for this note.</div>
      </section>
    );
  }

  const safeIndex = Math.min(index, cards.length - 1);
  const currentCard = cards[safeIndex];
  const progressPct = ((safeIndex + 1) / cards.length) * 100;

  const goTo = (nextIndex) => {
    setIndex(nextIndex);
    setFlipped(false);
  };

  return (
    <section aria-label="Flashcards" className="deck-wrapper">
      <div className="deck-progress">
        <strong style={{ color: "var(--color-text)" }}>Study deck</strong>
        <span>
          Card {safeIndex + 1} of {cards.length}
        </span>
      </div>

      <div className="progress-track" aria-hidden="true">
        <div className="progress-fill" style={{ width: `${progressPct}%` }} />
      </div>

      <Flashcard
        question={currentCard.question}
        answer={currentCard.answer}
        flipped={flipped}
        onToggle={() => setFlipped((prev) => !prev)}
      />

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginTop: "1.75rem",
          gap: "0.75rem",
          flexWrap: "wrap",
        }}
      >
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => goTo(safeIndex - 1)}
          disabled={safeIndex === 0}
        >
          ← Previous
        </button>
        <button
          type="button"
          className="btn btn-ghost"
          onClick={() => setFlipped((prev) => !prev)}
        >
          {flipped ? "Show prompt" : "Reveal answer"}
        </button>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => goTo(safeIndex + 1)}
          disabled={safeIndex >= cards.length - 1}
        >
          Next →
        </button>
      </div>
    </section>
  );
}

FlashcardDeck.propTypes = {
  flashcards: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.number,
      question: PropTypes.string.isRequired,
      answer: PropTypes.string.isRequired,
    })
  ),
};
