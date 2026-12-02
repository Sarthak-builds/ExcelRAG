---
name: design-system-create
description: Create or revise the ExcelRAG design system in context/design.md (tokens, typefaces, component rules), then regenerate the token files.
disable-model-invocation: true
---

# Create or revise the design system

Writes `context/design.md`. Read the `design-system` skill first: it defines precedence and how tokens reach code.

## Steps

1. **Brief.** Read `context/project-overview.md` (user, flows) and `architecture.md` §15 (screens). State the brief in 3 lines: subject, audience, primary job of the UI. Confirm it with the user.
2. **Plan** with the `frontend-design` skill's two-pass method, scoped to a data-dense finance app:
   - palette: 4–6 named base colours, then semantic roles (surface, text, muted, border, accent, success, warning, danger, citation-highlight, route-lookup, route-aggregate, route-hybrid, declined), each with a light and a dark value;
   - type: 1–2 families with Devanagari support and tabular figures; a type scale (5–7 steps);
   - spacing scale, radius scale (by hierarchy, not one value for all), shadow levels;
   - chart palette: 6 categorical colours + 1 sequential ramp, distinguishable in both themes and for colour-blind users;
   - component rules for every component listed in `design.md`.
3. **Review against the brief.** Mark each choice that would appear on any similar dashboard as a default; revise it or justify it in one line.
4. **Check contrast.** Every text/background pair meets WCAG AA in both themes. Show the ratios as a table.
5. **Get approval.** Show the plan (tables, no code). Wait for the user's yes.
6. **Write** `context/design.md`: fill every section; keep each token as `name: light / dark — use`. Keep the file the only place where values are defined.
7. **Regenerate** `frontend/src/styles/tokens.css` and the Tailwind theme (step 3 of `design-system`), if `frontend/` exists.
8. **Record**: if the change is a hard-to-reverse choice (typeface, brand colour), propose an ADR.

## Done

Every section of `design.md` is filled, every semantic role has a light and a dark value, the contrast table passes, and the user approved it.
