---
name: design-system
description: ExcelRAG's design system in context/design.md, the source of truth for every visual value. Use when building or changing any frontend UI (page, component, chart, state), touching colours, type, spacing or Tailwind theme, or when another UI skill needs the tokens.
---

# Design system

`context/design.md` is the **single source of truth** for every visual value in ExcelRAG: colour, type, spacing, radius, shadow, chart palette, component rules, states. Code consumes it; code never defines it.

## Precedence

1. `context/design.md`: tokens and component rules.
2. This skill: how tokens reach code.
3. `frontend-design`: taste, layout ideas, copy, self-critique. It applies only where `design.md` leaves an axis free. When it proposes a new palette or typeface, record the proposal in `design.md` first (via `/design-system-create`), then build.

## Steps

1. **Read** `context/design.md`. Read only the sections the task touches (the relevant component, plus the colour and type sections).
2. **Check coverage.** Every value the task needs exists as a token or component rule. A missing value is a **gap**: stop, name the gap, and propose the token (name + light + dark value). Continue after the user accepts and the token is written into `design.md`.
3. **Sync generated files** when `design.md` changed: regenerate `frontend/src/styles/tokens.css` (CSS custom properties, light on `:root`, dark on `[data-theme="dark"]` and `prefers-color-scheme: dark`) and the Tailwind theme extension that maps each token to a utility. These two files are generated output; every edit flows from `design.md`.
4. **Build** with semantic tokens only: `bg-surface`, `text-muted`, `border-subtle`, `var(--color-danger)`. Raw hex, rgb, px font sizes and arbitrary Tailwind values (`text-[13px]`, `bg-[#...]`) stay out of components.
5. **Cover the states** listed in `design.md` for every data view: loading, empty, error, and (for answers) declined.
6. **Done** when: every visual value in the diff traces to a `design.md` token; both themes render; keyboard focus is visible; text contrast meets WCAG AA (4.5:1 body, 3:1 large text and UI parts).

## ExcelRAG specifics

- The product is a **data-dense finance tool** for Indian SME staff. Legibility of numbers beats decoration.
- Numbers: tabular figures (`font-variant-numeric: tabular-nums`), right-aligned in tables, Indian grouping (`₹1,23,456.78`) exactly as the source cell shows.
- Citations are the core trust element: a citation chip and the highlighted rows in the sheet preview must share one highlight token.
- Route badges (lookup, aggregate, hybrid) and the declined state each have their own token; colour is never the only signal (pair with a label or icon).
- Charts take colours from the chart palette in `design.md`, in order.
- Text in Hindi (Devanagari) must render with the chosen font stack; check one Devanagari string per page.

## Related skills

| Skill | Reach for it when |
|---|---|
| `/design-system-create` | `design.md` is empty, or a token, typeface or component rule must be added or changed |
| `frontend-design` | layout ideas, visual hierarchy, UI copy, self-critique inside the token limits |
| `/ui-review` | a page or component is built and needs a check against `design.md` before a PR |
| `/prototype` | a throwaway UI sketch to answer a layout question before real build |
