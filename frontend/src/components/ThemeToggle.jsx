import { useTheme } from "../hooks/useTheme";

export default function ThemeToggle() {
  const { isStudent, isTeacher, toggleTheme } = useTheme();

  return (
    <button
      type="button"
      className="mode-switch"
      onClick={toggleTheme}
      aria-label={`Switch theme (currently ${isStudent ? "Student" : "Teacher"} mode)`}
    >
      <span
        className={`mode-switch-thumb${isTeacher ? " is-teacher" : ""}`}
        aria-hidden="true"
      />
      <span className={`mode-switch-option${isStudent ? " is-active" : ""}`}>
        Student
      </span>
      <span className={`mode-switch-option${isTeacher ? " is-active" : ""}`}>
        Teacher
      </span>
    </button>
  );
}
