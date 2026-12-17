# ExcelRAG — UI Design System

Source of truth for the UI tokens. The values live in `frontend/src/styles/index.css` (CSS variables and the Tailwind theme). Change a value here and there together.

## Principles
- Direction (2026-12-10): inspired by askpalette.com. A near-black page by default with a white theme one click away. A centered, large Geist headline. Pill-shaped controls. A floating pill bar for navigation. Large rounded cards. One accent colour, turmeric, which marks only the rows that hold the answer and the tint on a few badges.
- Two areas, one product. The landing page, the live workspace and the pipeline explainer share every token. The workspace calls the API. The pipeline explainer reads only recorded files. A screen never mixes the two.
- A card is one thing: one stage, one answer, one file, one recorded example. A card has a header with its name when it needs one. A card never holds only other cards.
- The landing page also holds the beta waitlist form. It posts to Supabase with a publishable key, never to our API, so the two-area rule still holds.
- The landing page shows real work: recorded questions and the rows search found. No invented numbers, and a stage that did not run says so.
- Motion answers an action. Colour changes take 120 ms. One answer fades in when it arrives. On the landing page the evidence row of the first example is highlighted by one sweep. The one other moving part is the landing hero backdrop: dots in `ink-3` that glow `mark` and dim on their own (`shared/DottedGlow.tsx`). It is decoration, fades out under the demo window, and draws one still frame under `prefers-reduced-motion`. Nothing else moves, and `prefers-reduced-motion` turns all of it off.
- Hindi and English sit side by side: both scripts must render without a fallback box.

## Colour tokens
### Dark (default)
| Token | Value | Use |
|---|---|---|
| page | #131313 | page |
| card | #1B1B1B | card surface |
| wash | #232323 | nav bar, code blocks, table header |
| line | #2E2E2E | card and input borders |
| ink | #F5F5F5 | text, primary pill |
| ink-2 | #A3A3A3 | secondary text |
| ink-3 | #8A8A8A | tertiary text |
| mark | #F2C648 | the evidence highlight, accent |
| ok | #5CC496 | passed, allowed |
| stop | #EE7A6D | blocked, declined, error |
### Light
page #FFFFFF · card #FFFFFF · wash #F5F5F5 · line #E6E6E6 · ink #141414 · ink-2 #595959 · ink-3 #6F6F6F · mark #F0BE2F · ok #2A7753 · stop #B0372B

## Typography
- Geist Sans (variable) for everything. Headings weight 500 on the landing page (letter spacing −0.03em at display size) and 600 in the app. Tabular numerals on.
- Geist Mono (variable) for code, SQL, row numbers and cell references.
- Hindi: Noto Sans Devanagari as the fallback in every stack.
- Landing display size `clamp(2.5rem, 6.4vw, 4.5rem)`. App scale: 36 / 24 / 20 / 16 / 14 / 12 px. Body line length at most 65 characters.

## Spacing
4 px base. Section gap 32 px in the app, 96 px between landing sections. Card padding 16–24 px.

## Radius and shadow
Buttons, badges, chips and the nav bar are pills (fully rounded). Cards 16 px; landing gallery cards 24 px. Inputs 12 px. Table cells and highlighted rows 8 px. Only the answer card and the landing example cards have a shadow (offset and soft blur, never a coloured halo). All other cards have a 1 px `line` border and no shadow.

## Layout and breakpoints
- Landing page: a floating pill bar, a centered hero, a tabbed demo window of recorded examples (sheet rows with the evidence row highlighted), four proof tiles, the steps as a list, a short FAQ, the waitlist, a closing call to action, and a footer band of spreadsheet cells with one turmeric cell. No label above a heading. Content up to 72 rem.
- Workspace: a floating pill bar (ExcelRAG, Ask, Files, a link to the explainer), content up to 64 rem. Ask has the conversation on the left and a source panel on the right from 1024 px.
- Explainer: a left spine (240 px) with the pipeline order, content up to 72 rem, and a link back to the workspace. Under 768 px the spine becomes a top strip.
- `/documentation` is reachable only by its address. No screen links to it.

## Components
Base parts are shadcn/ui (Radix + class-variance-authority), copied into `frontend/src/shared/kit/` and themed with the tokens above: Button, Input, Select, Badge, Alert, Card. Screens use them through `shared/ui.tsx`. No default shadcn colours, radius or shadow.
### Card
Surface `card`, 1 px `line` border, 16 px radius, a header row (title left, badge or action right) and a body. The `answer` variant adds the shadow.
### Citation chip
`[S1]` or `[SQL]` in the answer. A chip opens its source in the source panel: workbook, sheet, rows. It has a tint and a full border; a rounded box never gets a one-sided bar.
### Sheet preview (highlighted rows)
Table on a card. A straight row with the answer has the turmeric wash and a 3 px bar on its left edge. Flagged cells are underlined with the wash.
### Answer block
An answer card: route badge, answered or declined badge, the answer text with citation chips.
### Retrieval debugger columns
Vector | after fusion | BM25. Lines join the same row-group across lists; the labelled evidence line is turmeric and thicker.
### Tables
Header row on `wash` in ink-2, `line` rules between rows, no zebra stripes.

## Chart palette
A0 #9AA3C4 · A1 #C9772C · A2 #F5F5F5 on dark, #141414 on light · A3 #2A7753. Bars carry their value as text.

## States
### Loading
"Loading <what>…" in ink-2.
### Empty
Say what is missing and what makes it: in the workspace, the action ("Upload a workbook"); in the explainer, the command (`make demo-data`).
### Error
Border in stop, one line on what failed, one on how to fix it. No apology.
### Declined answer
A stop badge, the reason, and no sources.
