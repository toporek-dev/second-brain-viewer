---
name: tree-check
description: Check the shape of the knowledge-base tree - a Home note, one hub (type index) per top-level folder, hubs linked from Home, notes in the folder their type belongs to, no over-deep nesting. Report only. Use when the user asks to check the vault's tree, folder structure, hubs or organisation.
---

# Check the tree structure

This is about **shape** (folders, hubs, where notes live). For whether each note's links hold the tree together, use `link-check`. Report only.

## Steps

1. Run the script and keep only the shape findings: `no-home`, `folder-no-hub`, `groups`.
   ```bash
   python3 "{{KB_TOOLS}}/kb-tree.py" check --vault . --json
   ```
2. List the folders (two levels deep, `.md` counts only) and, for each `type: index` note, which folder it is in.
3. Check these yourself, and report each failure with the path:
   - Home (`type: home`) links to every top-level hub.
   - Every top-level folder with notes has exactly one hub. Two hubs in one folder is a finding too.
   - Most notes of one `type` share a folder. List the outliers, for example a `type: projekt` in `10-knowledge/`.
   - No note is deeper than 4 folders, and no folder holds a single note.
   - Templates are in a folder that `lint.excluded_dirs` or `link_deprioritise` covers in `.viewer.json`, so they don't join the tree.
4. Report:
   ```markdown
   ## Tree structure — <date>
   Home: [[Home]] → hubs: [[A]], [[B]] (missing: 30-learning)
   | Folder | Notes | Hub | Problems |
   ### Misplaced notes
   ### Suggested changes  (create hub X, move note Y; nothing done yet)
   ```
5. Moving files breaks Markdown links (`[x](../a.md)`). If you suggest moves, say which notes link to them.
