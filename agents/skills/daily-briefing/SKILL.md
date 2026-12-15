---
name: daily-briefing
description: Write today's briefing from the knowledge base - overdue and upcoming tasks, tasks carried over from the last daily note, meetings and 1:1s dated in the coming days, notes changed since yesterday. Use when the user asks for a daily briefing, "what's on today", or a start-of-day summary of their vault.
---

# Daily briefing

Read-only, unless the user asks you to create today's daily note.

## Steps

1. Collect the facts. Do not search the vault yourself for this part: the script decides what counts, so every agent gives the same answer.
   ```bash
   python3 "{{KB_TOOLS}}/kb-briefing.py" --vault . --json --days 7
   ```
2. If `daily.today` is null, ask whether to create today's note, and only on a yes run:
   ```bash
   python3 "{{KB_TOOLS}}/daily-note.py" --vault .
   ```
3. Open only the notes the JSON names and that you need for context (for example the note behind a meeting in `dated`), and read their first screen.
4. Write the briefing in exactly this shape. Leave out a section that has nothing in it, and keep each item to one line with a `[[wikilink]]` to its note:

   ```markdown
   ## Briefing — <today>
   **Overdue** — <task> (due <date>, [[Note]])
   **Due this week** — …
   **Carried over from <previous daily>** — …
   **Meetings & 1:1s** — <date> [[Note]]: <one-line purpose from the note>
   **Changed since yesterday** — [[Note]], [[Note]]
   **Suggested focus** — at most 3 items, picked from the lists above, overdue first
   ```
5. Don't make up tasks or dates. If the JSON is empty, say there is nothing due and stop.
