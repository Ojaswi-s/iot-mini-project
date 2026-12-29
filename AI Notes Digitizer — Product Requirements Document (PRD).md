# AI Notes Digitizer — Product Requirements Document (PRD)

## 1. Purpose

Enable students and teachers to convert handwritten or printed notes into structured, styled, and study-ready digital documents using AI, captured via a Raspberry Pi camera and processed through a web application.

## 2. Target Users

- **Students:** want fast, simple, visually engaging study material (flashcards, flowcharts, simplified summaries).
- **Teachers:** want clean, professional, shareable/printable documents (lesson plans, structured handouts, exportable content).

## 3. Goals & Success Metrics

- Reduce the time it takes to convert handwritten notes into usable study material.
- Provide at least three output formats per scan: outline, flowchart, flashcards.
- Achieve readable OCR output on reasonably neat handwriting (qualitative goal, since this is a mini-project rather than a measured KPI).
- Deliver a working role-based (student/teacher) experience with distinct styling.

## 4. User Stories

- As a student, I want to photograph my notes and get a flowchart so I can visually understand how concepts connect.
- As a student, I want auto-generated flashcards so I can quiz myself without manually writing them.
- As a student, I want a “Simplify” button so dense notes become easier to digest.
- As a teacher, I want a professional, printable version of structured content to hand out or archive.
- As a teacher, I want content classified by type (lesson plan vs. notes) so the right template is used automatically.
- As a user, I want to optionally export my structured notes to my own Notion workspace.

## 5. Functional Requirements

1. Capture an image via the Raspberry Pi camera (or manual upload as a fallback).
2. Preprocess the image (deskew, crop, enhance) before OCR.
3. Extract text via OCR.
4. Classify document type and target audience.
5. Structure text into: an outline (hierarchical), a flowchart (nodes/edges), and flashcards (Q&A pairs).
6. Render content in a role-based theme (student/teacher).
7. Allow “Simplify” re-generation of the outline at a different reading level.
8. Allow optional export of the current note to Notion (a page plus a flashcard database).
9. Persist all notes and let users browse their history.

## 6. Non-Functional Requirements

- Usable on a standard laptop browser, with no special plugins.
- Backend response time for structuring should be a few seconds per note (acceptable for a mini-project, not real-time).
- No student PII stored beyond what’s necessary for the demo.
- Notion export must fail gracefully, with a clear error message, if the integration isn’t configured.

## 7. Out of Scope (MVP)

- Real-time collaborative editing.
- A native mobile app (web-responsive only for now).
- Automatic grading of flashcards/quizzes.
- Multi-language OCR (English only for the MVP).

## 8. Feature Prioritization

| Priority | Feature |
| --- | --- |
| P0 (MVP) | Capture → OCR → Structuring → Outline/Flowchart/Flashcards rendering |
| P0 (MVP) | Student/Teacher theme switch |
| P1 | Simplify button |
| P1 | Document categorization/templates |
| P2 | Notion export |
| P2 | Teacher analytics dashboard |

## 9. Open Questions / Risks

- How will reading-level simplification be validated for accuracy?
- Will the Pi need to support multiple simultaneous users/classrooms, or just a single-device demo?
- What’s the policy on storing and handling real student-submitted content (privacy)?
