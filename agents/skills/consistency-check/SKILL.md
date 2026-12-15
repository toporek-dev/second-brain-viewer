---
name: consistency-check
description: Audit the knowledge base for inconsistencies - broken links, frontmatter that breaks the vault schema, tree problems, and content that contradicts itself across notes (status, dates, owners, duplicate notes). Report only; changes nothing. Use when the user asks to check, audit, lint or validate the vault or its consistency.
---

# Consistency check

Report only. Don't edit any file; offer the fixes at the end.

## 1. Mechanical checks (scripts: same result on every agent)

```bash
python3 "{{KB_TOOLS}}/vault-lint.py" --vault .
python3 "{{KB_TOOLS}}/kb-tree.py" check --vault . --json
```

A non-zero exit code means "problems found", not "the script failed". Group what they report by note.

## 2. Content checks (your judgement)

Look only at the notes most likely to clash: those with the same `type` (projects, people, meetings) and those that link to each other. Read their frontmatter and first screen. Report a finding only when you can quote both sides:

| Check | Example |
|---|---|
| Status vs. content | `status: done` but open `- [ ]` tasks remain; `status: active` and not changed for 90+ days |
| Facts that disagree | a person's role, team or manager differs between their note and a 1:1 note |
| Dates | a meeting `date:` that is after the daily note that describes it; `due::` before the project `start` |
| Duplicates | two notes about the same thing (`Project X.md`, `project-x.md`), or an alias that points at the wrong note |
| Orphaned decisions | a decision in a meeting note that never reached the project note it concerns |

## 3. Report

```markdown
## Consistency report — <date>
### Errors (from scripts)  — note: problem
### Warnings (from scripts)
### Content conflicts      — [[A]] says "…" ↔ [[B]] says "…" → suggested fix
### Summary                — N errors, M warnings, K conflicts; what to fix first
```

Then offer: tree problems → the `link-fix` skill; anything else → you edit, but only the notes the user picks.
