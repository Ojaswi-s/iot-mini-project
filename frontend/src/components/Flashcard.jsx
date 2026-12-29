import PropTypes from "prop-types";

export default function Flashcard({ question, answer, flipped, onToggle }) {
  const handleKeyDown = (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onToggle();
    }
  };

  return (
    <div className="flashcard-scene">
      <div className="flashcard-stack-back" aria-hidden="true" />
      <div
        role="button"
        tabIndex={0}
        aria-pressed={flipped}
        aria-label={
          flipped
            ? `Answer: ${answer}. Press Enter to show question.`
            : `Question: ${question}. Press Enter to reveal answer.`
        }
        onClick={onToggle}
        onKeyDown={handleKeyDown}
        className={`flashcard-inner${flipped ? " is-flipped" : ""}`}
      >
        <div className="flashcard-face flashcard-front">
          <span className="tag tag-muted">Prompt</span>
          <p className="flashcard-body">{question}</p>
          <div className="flashcard-footer">
            <span>Click card to flip</span>
            <span>
              or press <span className="kbd">Enter</span>
            </span>
          </div>
        </div>

        <div className="flashcard-face flashcard-back">
          <span className="tag tag-highlight">Answer</span>
          <p className="flashcard-body">{answer}</p>
          <div className="flashcard-footer">
            <span>Click to return to prompt</span>
            <span>
              or press <span className="kbd">Enter</span>
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

Flashcard.propTypes = {
  question: PropTypes.string.isRequired,
  answer: PropTypes.string.isRequired,
  flipped: PropTypes.bool.isRequired,
  onToggle: PropTypes.func.isRequired,
};
