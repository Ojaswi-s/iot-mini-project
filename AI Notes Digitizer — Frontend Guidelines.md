# AI Notes Digitizer — Frontend Guidelines

## 1. Tech Stack

- React (Vite) for the single-page application.
- Tailwind CSS (or CSS variables plus a small utility layer) for styling and theming.
- Mermaid.js or React Flow for flowchart rendering.
- Chart.js for any analytics/stats views.
- Fetch or Axios for API calls to the backend.

## 2. Project Structure

```
/src
  /components      (Flashcard, OutlineView, FlowchartView, ThemeToggle, etc.)
  /pages           (UploadPage, NoteView, HistoryPage, SettingsPage)
  /hooks           (useNote, useTheme, useUserProfile)
  /api             (api client functions: scanImage, getNote, simplifyOutline, exportToNotion)
  /themes          (student.css / teacher.css or theme token objects)
  /utils
  App.jsx
  main.jsx
```

## 3. Component Conventions

- One component per file, named with PascalCase matching the file name.
- Keep components presentation-focused; move data-fetching into hooks such as `useNote`.
- Props should be explicit and typed (PropTypes, or TypeScript if time allows).

## 4. Theming System

- Define design tokens as CSS variables at the root (`--color-bg`, `--color-accent`, `--font-size-base`, etc.).
- Maintain two token sets, `theme-student` and `theme-teacher`, toggled via a `data-theme` attribute on `<body>` based on the user’s profile role.
- Never hardcode colors or fonts directly inside components; always reference the CSS variables so switching themes requires no component changes.

## 5. State Management

- For a project this size, React’s built-in `useState`/`useContext` is sufficient; there’s no need for Redux.
- Keep a `UserProfileContext` (role, reading\_level) and a `NoteContext` (current note’s structured data) at the top level.

## 6. API Interaction Pattern

- Centralize all backend calls inside `/api`; never call `fetch` directly inside components.
- Handle loading and error states consistently (a shared `useApiCall` hook is recommended).
- Show a loading indicator during OCR/LLM calls, since they can take a few seconds.

## 7. Accessibility & Responsiveness

- Ensure flashcards and the outline are keyboard-navigable (tab/enter to flip a flashcard).
- Use relative units (rem/%) so the layout adapts between laptop- and tablet-sized screens.
- Maintain sufficient color contrast in both themes, especially the brighter student theme.

## 8. Naming Conventions

- Components: PascalCase (`FlashcardDeck.jsx`).
- Hooks: camelCase prefixed with `use` (`useNote.js`).
- CSS variables: kebab-case prefixed with `--` (`--color-accent`).

## 9. Do’s and Don’ts

- Do keep the Notion export button isolated in its own component so it can fail without breaking the rest of the note view.
- Do lazy-load the flowchart library if it’s heavy, to keep initial load fast.
- Don’t duplicate theme logic across components; always pull from the shared theme context/tokens.
- Don’t block the UI thread during OCR/LLM calls; always show async loading states.
