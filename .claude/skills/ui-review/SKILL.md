---
name: ui-review
description: Review a built ExcelRAG page or component against context/design.md, accessibility and UI states before a PR.
disable-model-invocation: true
---

# UI review

Audits frontend changes against `context/design.md`. Read the `design-system` skill first.

## Scope

Default: the frontend files changed since the merge-base with `main`. The user can name a page or component instead.

## Checks

Apply every check to every file in scope. Report each finding as `file:line — problem — fix`.

1. **Token drift**: raw hex/rgb/hsl, px font sizes, arbitrary Tailwind values, inline styles with visual values, colours not in `design.md`.
2. **Generated files**: `tokens.css` and the Tailwind theme match `design.md` (no hand edits).
3. **States**: each data view has loading, empty, error; answers also have declined. Error text says what happened and what to do.
4. **Accessibility**: AA contrast in both themes; visible keyboard focus; every control reachable by keyboard; labels on inputs and icon buttons; colour is never the only signal; `prefers-reduced-motion` respected.
5. **ExcelRAG specifics**: numbers use tabular figures and right alignment; ₹ values show exactly as the source cell; citation chip and highlighted rows share the highlight token; Devanagari text renders.
6. **Copy**: plain verbs, sentence case, glossary terms from `context/glossary.md` (for example "workbook", not "file"), one name per action through a flow.
7. **Visual check**: when a preview is available, open the page in light and dark, desktop and 375 px width; take screenshots; compare with `design.md` component rules.

## Done

Every check applied to every file in scope, findings listed by severity (blocker, should fix, nit), and a one-line verdict: ready for PR or not.
