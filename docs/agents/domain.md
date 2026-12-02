# Domain Docs

How the engineering skills read this repo's domain documentation.

## Before exploring, read these
- **`context/glossary.md`**: the single glossary (single-context repo). Do not create a root `GLOSSARY.md`.
- **`context/adr/`**: read ADRs that touch the area you are about to work in. Numbering: `0001-slug.md`, next number = highest + 1.

If a file does not exist, proceed silently.

## File structure
```
/
├── context/
│   ├── glossary.md
│   └── adr/
│       ├── 0001-postgres-pgvector-pg-search.md
│       └── ...
└── backend/src/excelrag/
```

## Use the glossary's vocabulary
When your output names a domain concept (spec, test name, task title, hypothesis), use the term as defined in `context/glossary.md`. Do not use the synonyms it lists under "Avoid". The glossary has no implementation details.

If a concept is not in the glossary, either you are inventing language (reconsider) or there is a real gap (note it for `/domain-modeling`).

## Flag ADR conflicts
If your output contradicts an existing ADR, say so explicitly:

> _Contradicts ADR-0002 (text-to-SQL on DuckDB), but worth reopening because…_
