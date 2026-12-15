---
name: add-1on1
description: Add a 1:1 meeting note for a person to the knowledge base, linked into the tree (up to the person's note, listed from it) with agenda, notes, decisions and action items, and carried-over actions from the previous 1:1. Use when the user wants to add, start, log or prepare a 1:1 / one-on-one with someone.
---

# Add a 1:1 note

## 1. Find the vault's conventions first

Follow what the vault already does. These defaults apply only when there is nothing to copy:

| What | How to find it | Default |
|---|---|---|
| Person note | the note whose name or `aliases` match the person; `type: person` | `10-knowledge/People/<Name>.md` |
| People hub | the `type: index` note the person notes point `up:` to | `10-knowledge/People/People.md` |
| Earlier 1:1s | notes with `up: "[[<Name>]]"` and `type: meeting` / `1on1`, or `1on1` in the name | — |
| Where 1:1s go | the folder of the earlier 1:1s | next to the person note: `10-knowledge/People/<Name>/` |
| File name | the pattern of the earlier ones | `YYYY-MM-DD 1on1 <Name>.md` (no `:` in file names) |
| Template | `90-meta/Szablony/1on1.md` or a `Templates/` folder | the one below |

If the person has no note yet, ask before creating one. A new person note gets `type: person`, `up: "[[People]]"` (the hub), and a line in the hub.

## 2. Gather context

- The person note: role, current topics.
- The latest earlier 1:1: its unchecked `- [ ]` action items are copied into "Carried over".
- Open tasks anywhere that mention `[[<Name>]]`.

## 3. Write the note

Date is today unless the user gives one. Quote frontmatter links, or they draw no graph line.

```markdown
---
type: meeting
date: YYYY-MM-DD
up: "[[<Name>]]"
person: "[[<Name>]]"
related: []
---
# 1on1 <Name> — YYYY-MM-DD

## Carried over
- [ ] … ([[previous 1on1 note]])

## Agenda
-

## Notes

## Decisions

## Action items
- [ ] … [owner:: <who>] [due:: YYYY-MM-DD]
```

If the user gave notes, sort them into the sections. Don't invent content.

## 4. Link it into the tree

1. If the person note has a 1:1 list (a `## 1on1` / `## Meetings` section or similar), add `- [[<new note>]]` there. Don't add one if it doesn't.
2. Check:
   ```bash
   python3 "{{KB_TOOLS}}/kb-tree.py" check --vault . --json
   ```
   The new note must not appear in any finding. If it does, fix it before you finish.
3. Report the path of the new note and what you carried over.
