---
name: link-check
description: Verify that every note is linked into the knowledge-base tree - exactly one up link that resolves, a chain of up links ending at Home with no cycles, hubs listing their child notes, one connected link graph. Report only. Use when the user asks to verify links, find orphan or unlinked notes, or check up links.
---

# Verify tree linkage

Report only. The script is the authority, because it uses the viewer's own link resolver: what it calls broken is what the graph shows as broken. Don't re-derive this by grepping.

## Steps

1. ```bash
   python3 "{{KB_TOOLS}}/kb-tree.py" check --vault . --json
   ```
   Exit code 1 means errors were found.
2. Present the findings grouped by code, errors first, with each note as a `[[wikilink]]`:

   | Code | Meaning | Fix |
   |---|---|---|
   | `up-missing` | no `up:` | add `up: "[[Hub]]"`, automatic if the folder has one hub |
   | `up-bare` | `up: Name` without brackets | `up: "[[Name]]"`, automatic |
   | `up-broken` | the target doesn't exist | needs a person: create the note or fix the name |
   | `up-cycle` | A → B → A | needs a person: pick the real parent |
   | `up-multiple` | several parents | needs a person: keep one, move the others to `related:` |
   | `unrooted` | the chain stops before Home | fix the note where it stops |
   | `hub-missing-child` | the hub doesn't list the note | automatic |
   | `groups` | separate islands in the graph | follows from the rows above |

3. Finish with counts and say which findings `link-fix` can fix on its own: those that carry a `fix` key in the JSON.
