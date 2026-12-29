# AI Notes Digitizer — Solution Document

## 1. Problem Statement

Students take handwritten notes that are hard to review, lack structure, and don’t easily convert into study aids like flashcards or visual summaries. Teachers face a similar problem when converting raw notes or materials into professional, shareable documents. This project builds an IoT + AI pipeline that scans handwritten or printed pages and automatically turns them into structured, styled, and interactive study material.

## 2. Solution Summary

A Raspberry Pi with a camera module captures a photo of a notebook page. The image is sent to a backend service that runs OCR to extract text, then uses an LLM to restructure that text into an outline, a flowchart (concept map), and flashcards. A web frontend renders this content with role-based styling — a simplified, colorful view for students and a clean, professional view for teachers — and offers an optional one-click export to Notion.

## 3. High-Level Architecture

```
[Pi Camera] --image--> [Pi: OpenCV preprocessing] --HTTP POST--> [Backend API]
                                                                      |
                                                     [OCR Engine: Tesseract / TrOCR]
                                                                      |
                                                        [LLM: structuring + classification]
                                                                      |
                                                              [SQLite Database]
                                                                      |
                                                        [Frontend: Outline / Flowchart / Flashcards]
                                                                      |
                                                       (optional) [Notion API export]
```

## 4. Core Components

- **Capture Client (Raspberry Pi):** triggers photo capture, crops/deskews image, sends it to the backend.
- **Backend API (Flask/FastAPI):** orchestrates OCR, LLM structuring, classification, and storage.
- **OCR Engine:** converts image to raw text (Tesseract for printed text, TrOCR for handwriting).
- **LLM Structuring Service:** converts raw text into JSON (outline, flowchart nodes/edges, flashcards), and classifies document type and target audience.
- **Database (SQLite, upgradeable to PostgreSQL):** stores notes, structured JSON, and user profile/preferences.
- **Frontend (React):** renders outline/flowchart/flashcards, switches theme by role, offers “Simplify” and “Export to Notion.”
- **Notion Export Module (optional):** converts structured JSON into Notion blocks/database rows via the Notion API.

## 5. Role of AI/ML

- **OCR (vision model):** pixel-to-text conversion.
- **LLM structuring:** converts flat text into a hierarchy and a graph (nodes/edges) for the flowchart — the core “intelligence” of the product.
- **LLM question generation:** produces flashcards from the structured content.
- **LLM classification:** determines document type (lecture notes, lab report, study guide, lesson plan, etc.) and recommends a template.
- **LLM rewriting:** powers the “Simplify” feature, adjusting reading level on demand.

## 6. Personalization & Theming

Two first-class roles — student and teacher — drive a CSS-variable-based theme switch (colors, density, typography) plus different default tab layouts (flashcards-first for students, outline/export-first for teachers).

## 7. Notion Integration (Optional Module)

Kept isolated from the core pipeline. Requires a user-provided Notion integration token and a manually shared target page. Converts outline into blocks, flashcards into a Notion database, and the flowchart into an uploaded image.

## 8. Assumptions & Constraints

- Handwriting legibility affects OCR accuracy; messy handwriting may require a manual text-correction step.
- LLM-generated content (flashcards, summaries) should be reviewed by a teacher before being treated as authoritative.
- The Raspberry Pi and the web backend communicate over the same local network (Wi-Fi), not via a direct cable.

## 9. Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Poor OCR accuracy on handwriting | Add a manual text-correction step before structuring |
| LLM hallucinating incorrect content | Add a “review before export” step, especially for teacher use |
| Notion API/account setup friction | Keep Notion export fully optional and isolated |
| Privacy of student data sent to third-party APIs | Avoid storing personally identifiable info; get institutional sign-off before real deployment |

## 10. Future Scalability

Move OCR/LLM calls to a queue (Celery/Redis) for batch processing of whole notebooks; migrate SQLite to PostgreSQL; add multi-user accounts and a teacher analytics dashboard; support additional languages.
