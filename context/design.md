# ExcelRAG — UI Design System

Source of truth for the UI tokens. The values live in `frontend/src/styles/index.css` (CSS variables and the Tailwind theme). Change a value here and there together.

## Principles
- The product is a ledger. The page is ruled paper, the ink is indigo, and the only highlighter is turmeric. Turmeric marks one thing: the rows that hold the answer.
- Structure is information. A section has a rule on top and a title. Numbers appear only where the content is a real sequence (the pipeline stages).
- Show real data. Every screen reads a file the pipeline wrote. No invented numbers, and a stage that did not run says so.
- Hindi and English sit side by side: both scripts must render without a fallback box.

## Colour tokens
### Light (ledger paper)
| Token | Value | Use |
|---|---|---|
| paper | #F3F6EF | page |
| paper-2 | #E8EEE3 | side nav, code blocks |
| rule | #C9D9CB | ledger lines, borders |
| ink | #18214D | text, primary button |
| ink-2 | #48527A | secondary text |
| ink-3 | #5F688C | tertiary text, step numbers |
| mark | #F0BE2F | the evidence highlight |
| ok | #2A7753 | passed, allowed |
| stop | #B0372B | blocked, declined, error |
### Dark (night ledger)
paper #0E1330 · paper-2 #151B3F · rule #28306A · ink #E8EBFB · ink-2 #AAB2D8 · ink-3 #7E87B0 · mark #F2C648 · ok #5CC496 · stop #EE7A6D

## Typography
- Display: Newsreader (variable), for page and section titles and big numbers.
- Text and data: Hanken Grotesk (variable), tabular numerals on.
- Hindi: Noto Sans Devanagari as the fallback in both stacks.
- Scale: 48 / 36 / 24 / 20 / 16 / 14 / 12 px. Body line length at most 65 characters.

## Spacing
4 px base. Section gap 32 px. Panel padding 12–16 px. The page ruled lines repeat every 32 px.

## Radius and shadow
Radius 2 px everywhere (paper has corners, not pills). No shadows: separation comes from rules.

## Layout and breakpoints
Left spine (240 px) with the pipeline order, content up to 1152 px. Under 768 px the spine becomes a top strip.

## Components
Base parts are shadcn/ui (Radix + class-variance-authority), copied into `frontend/src/components/kit/` and themed with the tokens above: Button, Input, Select, Badge, Alert. Screens use them through `components/ui.tsx`. No default shadcn colours, radius or shadow.
### Citation chip
`[S1]` or `[SQL]` in the answer; the list below names workbook, sheet and rows.
### Sheet preview (highlighted rows)
Table on solid paper. A row with the answer has the turmeric wash and a 3 px bar on its left edge. Flagged cells are underlined with the wash.
### Answer block
Route badge, answered or declined badge, the answer text, then the sources.
### Retrieval debugger columns
Vector | after fusion | BM25. Lines join the same row-group across lists; the labelled evidence line is turmeric and thicker.
### Tables
Header row in ink-2, rules between rows, no zebra stripes.

## Chart palette
A0 #9AA3C4 · A1 #C9772C · A2 #18214D (dark: #E8EBFB) · A3 #2A7753. Bars carry their value as text.

## States
### Loading
"Loading <what>…" in ink-2.
### Empty
Say what is missing and the command that makes it (`make demo-data`).
### Error
Border in stop, one line on what failed, one on how to fix it. No apology.
### Declined answer
A stop badge, the reason, and no sources.
