# Agent skills and plugins

Skills that let a coding agent maintain a vault: briefings, 1:1 notes, consistency and tree checks.
They are written once and work the same in **Claude Code**, **OpenAI Codex** and **Google Antigravity (agy)**.

> Not the same as the viewer's plug-ins ([docs/plugins.md](../docs/plugins.md)): those are JavaScript views inside
> the viewer. These are instructions for an AI agent working in your vault.

## Layout

```
agents/
├── targets.json                 where each agent looks for skills inside a vault
├── skills/<name>/SKILL.md       one skill: frontmatter (name, description) + instructions
│                    [scripts/, templates, …]   optional files the skill refers to
└── plugins/<name>/plugin.json   a named bundle of skills: {"name", "description", "skills": [...]}
tools/
├── kb-tree.py                   tree structure and linkage: check / fix (dry run, --apply)
├── kb-briefing.py               facts for the daily briefing
├── vault-lint.py, daily-note.py
└── install-agent-skills.py      copies skills into a vault for each agent
```

## Why it gives the same result on every model

1. **One format.** `SKILL.md` with `name` + `description` frontmatter is the Agent Skills format that Claude Code,
   Codex and Antigravity all load. No agent-specific syntax, tool names or slash commands are used in a skill.
2. **Facts come from scripts, not from the model.** Anything that can be decided mechanically (what a broken link
   is, which tasks are overdue, which fix is safe) is in a stdlib-only Python script that uses the viewer's own link
   resolver, with `--json` output. The skill tells the agent to run it and how to present the result. Models only do
   the parts that need judgement: wording, and spotting content that contradicts itself.
3. **Fixed output shapes.** Each skill says exactly what its report looks like.
4. **Writes are explicit.** A skill that changes notes does a dry run, asks, then applies (`kb-tree.py fix --apply`).

## Install into a vault

```bash
python3 tools/install-agent-skills.py --list
python3 tools/install-agent-skills.py --vault ~/notes                    # all skills, all agents
python3 tools/install-agent-skills.py --vault ~/notes --agents claude    # just one agent
python3 tools/install-agent-skills.py --vault ~/notes --plugin kb-maintenance
python3 tools/install-agent-skills.py --vault ~/notes --uninstall
```

Skills are copied (not linked) to `.claude/skills/`, `.agents/skills/` and `.agent/skills/` in the vault. `{{KB_TOOLS}}`
becomes the absolute path of this repo's `tools/`, and a marked block in the vault's `AGENTS.md` lists the skills for
agents that read `AGENTS.md`. Re-run the command after updating this repo. Folders you made yourself (no `.kb-installed`
marker) are never touched. If your agent version reads skills from another folder, change `agents/targets.json`.
Add the three folders to the vault's `.gitignore` if you don't want them in its history.

## Skills

| Skill | Changes notes? | Script |
|---|---|---|
| `daily-briefing` | only today's daily note, if you say yes | `kb-briefing.py`, `daily-note.py` |
| `consistency-check` | no | `vault-lint.py`, `kb-tree.py check` |
| `add-1on1` | yes: the new note, and the person's 1:1 list | `kb-tree.py check` |
| `tree-check` | no | `kb-tree.py check` |
| `link-check` | no | `kb-tree.py check` |
| `link-fix` | yes, after a dry run and your OK | `kb-tree.py fix` |

The tree rules (one `up:` link per note, hubs of `type: index`, everything reachable from Home) are those in
[docs/note-linking.md](../docs/note-linking.md). `kb-tree.py` reads the `"lint"` key of the vault's `.viewer.json`:
`excluded_dirs`, `excluded_files`, `hub_types` (default `["home", "index"]`) and `tree_exempt_types` (default `["home"]`;
add `"daily"` if daily notes shouldn't need an `up:`).

## Adding a skill

1. `agents/skills/<name>/SKILL.md`. The folder name must equal `name:` (lowercase, digits, `-`). Use a short
   verb-style name that says what it does (`link-fix`, not `kb-fix-tree-linkage`); related skills share a first word
   (`tree-…`, `link-…`) so they sit together when an agent lists or autocompletes them.
2. Write the `description` as *what it does + when to use it*: agents use it to decide when to load the skill.
3. Put every deterministic step in a script under `tools/` (stdlib only, `--json`), and call it as
   `python3 "{{KB_TOOLS}}/<script>.py" --vault .`.
4. Say which notes it may change and when it must ask first.
5. Add it to a plugin's `skills` list if it belongs to a bundle. `python3 -m unittest discover tests` checks every skill's frontmatter.
