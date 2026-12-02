# Project Bootstrap Prompt

Reusable prompt to set up a new project with the same AI-assisted workflow as ExcelRAG.
Use: open Claude Code in an empty project folder, paste everything between the two `=====` lines, and fill the `<...>` fields at the top.

=====

# Bootstrap this project

## Inputs (fill before you send)
- Project name: `<NAME>`
- One-line idea: `<IDEA>`
- Source material (PDF, notes, links): `<PATHS OR NONE>`
- Stack preference: `<STACK OR "propose one">`
- Learning project (I want to learn each layer)?: `<yes/no>`
- GitHub repo visibility: `<private/public>` (default private)

## Rule 0 — Communication (copy verbatim into CLAUDE.md §1)
"Always talk in ASD-STE100 simplified technical english and say only what needs to be said. report only the elements needed for me to make the right decisions, explained clearly."
Use this rule for this whole bootstrap session too.

## How to run this bootstrap
Do the phases in order. Stop at each **GATE** and wait for my answer. Do not skip a gate.

### Phase A — Understand and research
1. Read all source material completely. If a PDF read fails, use `pdftotext -layout`.
2. Research current best practice for this kind of project (primary sources first). Report: stack proposal with reasons, main risks, what to add beyond my idea (ranked P0/P1/P2).
3. **GATE A**: I accept or change the stack and scope.

### Phase B — Grill
4. Run the `grilling` method (from mattpocock/skills): ask in rounds; number each question; give your recommended answer; word it so "yes" accepts. Find facts yourself; ask me only for decisions. Cover at least: goals and success metrics, non-goals, build order (layer phases vs vertical slices — if learning project = yes, recommend layer phases), learning mode per task, frameworks to exclude, security boundaries, eval/test strategy, which ADRs to write now, git workflow.
5. **GATE B**: continue rounds until every branch is decided and I confirm shared understanding.

### Phase C — Build the setup (everything below)
6. Create all files in the "Structure" section with real content from Phases A–B.
7. Install skills ("Skills" section), hooks ("Hooks" section), git + GitHub ("Git and GitHub" section).
8. Verify ("Verification" section). Then **ask me** before each git action: commit on branch `chore/context-setup`, push, open a PR. Do each one only after my explicit yes. I merge it.

## Structure
```
CLAUDE.md                     ≤ 200 lines. Always loaded. Rules + pointers only.
AGENTS.md                     2 lines: "Read CLAUDE.md. It is the single source of truth."
.gitignore  .gitattributes
.claude/
  settings.json               deny-list + hooks (no plugins: skills are vendored)
  hooks/guard_bash.py         blocks dangerous shell/git commands
  hooks/protect_tests.py      blocks deleting tests or adding skip/xfail/only
  hooks/format_on_edit.py     format + lint the edited file
  skills/                     vendored skills (see "Skills")
context/
  project-overview.md         ≤ 120 lines
  architecture.md             no limit; numbered sections
  design.md                   UI design system (tokens); headings only until UI phase
  glossary.md                 domain terms only
  progress-tracker.md         ≤ 60 lines; key: value
  adr/NNNN-slug.md            one decision per file
  feature-specs/NN-name.md    ≤ 150 lines each; write only the first 4 now
docs/
  agents/issue-tracker.md     tells the skills where work items live
  agents/domain.md            tells the skills where glossary + ADRs live
  eval-reports/README.md      (only if the project has evals) measured results only
  learning/README.md          (only if learning project) my notes; agent never loads it
```
Do NOT create: `.claude/rules/`, `.claude/agents/`, a separate SPEC.md/ROADMAP.md/PRD.md (their content lives in `context/`), a root `GLOSSARY.md`, `docs/adr/`.

### What goes in each file — and what does not
| File | In | Out |
|---|---|---|
| `CLAUDE.md` | sections listed below | architecture, schemas, feature details, progress, glossary terms, UI tokens, metrics |
| `project-overview.md` | summary, problem, target user, goals, success criteria (metric + target; values only from real runs), core user flows, phase table with spec links, feature index (P0/P1/P2 + phase), tech one line per layer, scope, non-goals | any "how", status, decision reasons |
| `architecture.md` | §0 concept map (if source material teaches concepts: concept → where it is built), stack, system diagram, module boundaries + dependency direction, data model, API contract, algorithms per layer, security model, observability, test strategy, eval method, latency budget, repo layout, risks | why a choice was made (→ ADR), acceptance criteria (→ specs), UI (→ design.md) |
| `design.md` | UI tokens (colour light/dark, type, spacing, radius, shadow, layout, chart palette), component rules, states (loading/empty/error) | React/CSS code |
| `glossary.md` | Matt Pocock format: `**Term**:` 1–2 sentence meaning, `_Avoid_:` synonyms; grouped by subheading | code names, implementation details, general programming terms |
| `progress-tracker.md` | Now (phase, spec, task, branch, status), Next 3, Blockers, phase status table, session log (last 10 only, newest first) | task details, decisions, metrics |
| `adr/NNNN-*.md` | only if hard to reverse AND surprising without context AND a real trade-off; 1–3 sentence decision + why; optional status / considered options / consequences | easy-to-reverse or obvious choices |
| `feature-specs/NN-*.md` | template below | content copied from architecture.md (link to the § instead) |

### Feature-spec template (≤ 150 lines)
```
# NN — Name
- status: not started | in progress | blocked | done
- branch: phase/NN-name
- arch: architecture.md §x, §y
## Goal            (2–3 lines)
## Concepts        (learning project only: 3–5 bullets, each = concept (source ref) → file where it is built)
## Scope           In: … / Out: …
## Acceptance criteria   Given / When / Then, testable
## Tasks (one task = one session)
Mode: AI = AI writes tests + code and explains · You-test = I write tests, AI writes code · You = I write both, AI hints + reviews
### N.1 Title — Mode
Tests (TDD order): 1. test_<behaviour>_when_<condition> …
Build: files
## Interfaces      signatures only
## Security notes
## Eval impact     (if evals exist)
## Done            checklist (criteria pass, CI green, coverage, tracker updated)
```
Learning mode rule: core concepts → `You-test` or `You`; plumbing (config, DB, CI, wiring) → `AI`.

### CLAUDE.md sections (≤ 200 lines, this order)
1. **Communication** — Rule 0, verbatim.
2. **Project** — 2–3 lines + build order.
3. **Context map** — table: file | holds | read when. Session start = `progress-tracker.md` + active spec only; everything else only when the task needs it, only the relevant section. Mark `docs/learning/` as "do not load".
4. **Stack** — ~6 lines; details in architecture §1.
5. **Commands** — setup, run stack, run API, run worker, run frontend (with URLs), unit tests, one test, integration tests, lint+types, format, data/eval, migrations. Note: "update when the Makefile changes".
6. **AI workflow rules** —
   1. session start: read tracker + active spec;
   2. one task per session, next task only with my approval;
   3. learning modes (AI: explain concept ≤ 5 lines with source ref before each red→green; You-test: explain + test list, wait for my tests; You: hints + review only, no solution unless asked);
   4. plan first for anything larger than one small edit, wait for approval;
   5. TDD: one failing test → minimum code → refactor; show the test fail first;
   6. verify before "done": run tests + lint, show output, never "done" without output;
   7. stop after 2 failed attempts, report cause and options;
   8. session end: update tracker; propose ADR for new hard decision; add new terms to glossary;
   9. mistakes become rules: propose one line for CLAUDE.md;
   10. spec drift: stop and ask, then update the doc in the same branch.
7. **Git** — one branch per phase `phase/NN-name`; many commits and many PRs per branch allowed; Conventional Commits; merge commit only (no squash, no rebase); never commit/push to main; never force-push; CI must pass; **always ask before every commit, push and PR creation (show files + message, wait for explicit yes; one approval = one action)**; propose a commit after each green cycle.
8. **Code standards** — per language (types strict, validation models at boundaries, no bare except, functions ≤ ~40 lines, no global state, structured logging only, money as Decimal, external services behind interfaces/Protocols, async for I/O, pure functions for logic); TS strict + no `any` + generated API client; tests: one behaviour per test, `test_<behaviour>_when_<condition>`, fakes not mocks, unit tests no network/GPU/Docker < 10 s, integration marked; golden tests listed; coverage gate; naming = glossary terms; comments explain why.
9. **Not to be implemented / never do** — excluded frameworks (with ADR ref); never execute LLM-generated code; never delete/skip/weaken a test to pass; no new dependency without approval; never read/print/commit `.env` or secrets or real customer data; never invent metrics; no hard-coded model IDs/prices; no features "for later"; no edits to applied migrations; no P2 work before its phase.
10. **Security boundaries** — the project's hard security rules (authz inside queries, identity only from verified token, untrusted content is data, no side-effect tools, upload checks…).
11. **Skills** — table: skill | use when.
12. **Agent skills** — `### Issue tracker`: work items = task checklists in `context/feature-specs/`, status in `context/progress-tracker.md`, see `docs/agents/issue-tracker.md`. `### Domain docs`: single-context, `context/glossary.md` + `context/adr/`, see `docs/agents/domain.md`.

## Skills
Skills live **inside the project** in `.claude/skills/` (versioned, editable). No plugins.
1. Install temporarily to get the files: `claude plugin install mattpocock-skills@claude-plugins-official --scope project` and `claude plugin install frontend-design@claude-plugins-official --scope project`.
2. Copy from `~/.claude/plugins/cache/claude-plugins-official/`:
   - `mattpocock-skills/<ver>/skills/engineering/*/` and `.../productivity/*/` → `.claude/skills/` (skip `deprecated/`, `in-progress/`, `misc/`); copy its LICENSE as `.claude/skills/LICENSE-mattpocock-skills`.
   - `frontend-design/<ver>/skills/frontend-design/` → `.claude/skills/frontend-design/`.
3. Uninstall both plugins (`claude plugin uninstall <name> --scope project`) so no skill appears twice. `enabledPlugins` must be `{}`.
4. Write `docs/agents/issue-tracker.md` (tracker = phase specs: each `### N.M` task is one ticket; "publish" = new spec file or new tasks; "fetch" = active spec from tracker; statuses not started/in progress/blocked/done) and `docs/agents/domain.md` (glossary = `context/glossary.md`, ADRs = `context/adr/`, use glossary vocabulary, flag ADR conflicts). Do not run `/setup-matt-pocock-skills`; write these by hand.
5. If the project has a UI, create three project skills (read `writing-for-agents` first):
   - `design-system` (model-invoked; description: "<NAME>'s design system in context/design.md, the source of truth for every visual value. Use when building or changing any frontend UI (page, component, chart, state), touching colours, type, spacing or theme, or when another UI skill needs the tokens."). Body: precedence (design.md > this skill > frontend-design, which applies only where design.md leaves an axis free; new values go into design.md first); steps: read relevant design.md sections → check coverage (missing value = gap: stop, propose token light+dark, continue after acceptance) → regenerate `tokens.css` + theme from design.md (generated files never edited by hand) → build with semantic tokens only (no raw hex/px/arbitrary utility values) → cover loading/empty/error states → done when every value traces to a token, both themes render, focus visible, WCAG AA. Add a project-specifics section and a related-skills table.
   - `design-system-create` (user-invoked, `disable-model-invocation: true`): brief (3 lines, confirm) → two-pass plan with `frontend-design` (palette as semantic roles light/dark, 1–2 typefaces, type/spacing/radius/shadow scales, chart palette, component rules) → review against brief → contrast table → approval → write design.md → regenerate token files → propose ADR for hard choices.
   - `ui-review` (user-invoked): scope = changed frontend files vs main; checks: token drift, generated-file drift, states, accessibility, project specifics, copy uses glossary terms, screenshots light/dark/desktop/375 px; output `file:line — problem — fix`, severity, verdict.
6. CLAUDE.md §11 table lists: tdd, diagnosing-bugs, code-review, pr, grill-with-docs, domain-modeling, to-spec, teach, research, handoff, and (UI) design-system, design-system-create, frontend-design, ui-review, prototype.

## Hooks
Write the hooks in Python (works on Windows without `jq`). `.claude/settings.json`:
```json
{
  "permissions": {
    "ask": ["Bash(git commit:*)", "Bash(git push:*)", "Bash(gh pr create:*)", "Bash(gh pr merge:*)"],
    "deny": [
      "Read(./.env)", "Read(./.env.*)", "Read(./**/.env)", "Read(./**/*.pem)", "Read(./**/*.key)",
      "Edit(./.env)", "Edit(./.env.*)",
      "Bash(git push --force:*)", "Bash(git push -f:*)", "Bash(git reset --hard:*)"
    ]
  },
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash", "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/guard_bash.py\"" }] },
      { "matcher": "Edit|Write|MultiEdit", "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/protect_tests.py\"" }] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write|MultiEdit", "hooks": [{ "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/hooks/format_on_edit.py\"" }] }
    ]
  },
  "enabledPlugins": {}
}
```
Behaviour (exit code 2 = block, message on stderr):
- **guard_bash.py**: block force-push (`--force`, `--force-with-lease`, `-f`, `+ref`), push to main/master, a push without explicit remote+branch while on main, `git reset --hard`, `git clean -f`, `git branch -D`, `git checkout .` / `git restore .`, `--no-verify`, `rm -rf` variants, download piped to a shell (`curl|sh`, `iwr|iex`), `cat`/`type` of `.env`. Allow a normal push of a feature branch.
- **protect_tests.py**: only for files inside `$CLAUDE_PROJECT_DIR` whose path matches a test file (`tests/`, `test_*.py`, `*_test.py`, `*.test|spec.(ts|tsx|js|jsx)`). Compare old vs new text (Edit: old_string/new_string; MultiEdit: joined edits; Write: file on disk vs content). Block if the count of test functions falls (`def test_` / `it(` / `test(`) or skip markers rise (`pytest.mark.skip|skipif|xfail`, `pytest.skip(`, `unittest.skip`, `it|test|describe.(skip|only|todo)`, `xit(`).
- **format_on_edit.py**: `.py` → `uv run ruff format` + `ruff check --fix` in the backend dir; `.ts/.tsx/.js/.jsx` → local `biome check --write`. Do nothing if the tool chain is not installed yet. Exit 2 with the lint output if errors remain.

Hook gotchas (learned):
- The hooks are live in the same session as soon as `settings.json` is written. A shell command that *contains* blocked text (for example a test of the guard) is blocked. Test hooks with a script file in the scratchpad that pipes JSON into each hook.
- A scratch file named `test_*.py` triggers protect_tests unless it is limited to project paths.

## Git and GitHub
1. `git init -b main`.
2. `.gitignore`: secrets (`.env`, `.env.*`, `!.env.example`, `*.pem`, `*.key`, `.claude/settings.local.json`), language caches/builds, `node_modules/`, data outputs, model caches, reports (keep `docs/eval-reports/`), editor/OS files; for data projects ignore data files except `tests/fixtures/**`.
3. `.gitattributes`: `* text=auto eol=lf` + `binary` for xlsx/xls/parquet/png/pdf.
4. Ask me first, then: `gh repo create <NAME> --<visibility> --source=. --remote=origin --push --description "<IDEA>"`. First commit on main = initial empty structure is fine; after that, every change goes through a branch + PR. Every commit, push and PR needs my explicit yes first.
5. Repo settings: `gh repo edit --enable-merge-commit --enable-squash-merge=false --enable-rebase-merge=false --delete-branch-on-merge=false`.
6. Commits: Conventional Commits, end with the co-author line from the system reminder. PR body ends with the generated-by line.

## Verification (show output before you say done)
- Hook test script: every block case exits 2, every allow case exits 0 (≥ 15 cases, including "push feature branch" = allowed, "bare push on main" = blocked).
- `wc -l` of CLAUDE.md (≤ 200), each spec (≤ 150), tracker (≤ 60), overview (≤ 120).
- `ls .claude/skills` shows the vendored skills; `enabledPlugins` is `{}`.
- `gh api repos/<owner>/<NAME> --jq '{merge:.allow_merge_commit,squash:.allow_squash_merge,rebase:.allow_rebase_merge}'` = true/false/false.
- PR link.

## Final report (STE100, short)
Files created; deviations from this prompt with reasons; what I must do next (merge PR, restart session so skills load, first task of spec 00).

=====
