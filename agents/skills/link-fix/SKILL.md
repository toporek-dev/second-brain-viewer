---
name: link-fix
description: Repair knowledge-base tree links - quote bare up names as wikilinks, add a missing up link to the folder's hub, list missing child notes in their hub - with a dry run first, and propose (not apply) fixes for cycles, broken targets and multiple parents. Use when the user asks to fix links, fix up links, connect orphan notes or repair the tree.
---

# Fix tree linkage

Changes notes. Always show the plan and get a yes before writing.

## Steps

1. If the vault is a git repo, check `git status`. If there are uncommitted changes, tell the user, so the fix can be told apart from their own work.
2. Dry run. Nothing is written:
   ```bash
   python3 "{{KB_TOOLS}}/kb-tree.py" fix --vault . --json
   ```
   Each edit is `{file, action, line}`:
   - `rewrite-up`: replaces the `up:` line;
   - `insert-up`: adds an `up:` line at the end of the frontmatter;
   - `append-child`: adds a `- [[Note]]` line at the end of a hub.
3. Show the edits as a table and ask. On a yes:
   ```bash
   python3 "{{KB_TOOLS}}/kb-tree.py" fix --vault . --apply
   ```
   Then run the dry run again. An `insert-up` can lead to an `append-child`, so repeat until it plans 0 edits. That takes 3 rounds at most.
4. The script leaves these for you to **propose**. Edit only the ones the user approves:
   - `up-broken`: find the closest existing note name. If there is none, offer a stub with `type` and `up:`;
   - `up-cycle`: suggest the parent that matches the folder (and the hub) and say which link to drop;
   - `up-multiple`: keep the parent in the same folder and move the others to `related:`;
   - `up-missing` with no single hub nearby: suggest the hub by the note's `type` and folder;
   - `unrooted`: fix the note where the chain stops, not every note below it.
   Keep frontmatter links quoted: `up: "[[Name]]"`.
5. Finish with:
   ```bash
   python3 "{{KB_TOOLS}}/kb-tree.py" check --vault .
   python3 "{{KB_TOOLS}}/vault-lint.py" --vault .
   ```
   Report the before and after counts, and the files you changed.
