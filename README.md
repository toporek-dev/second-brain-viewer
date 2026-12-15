# second-brain-viewer

A local browser viewer for a folder of Markdown notes (an Obsidian-style "second brain").
One Python file, standard library only — nothing to install.

- File tree, full-text search, tabs
- Obsidian syntax: `[[wikilinks]]`, `![[embeds]]`, callouts, backlinks
- Graph of links between notes
- Chat with your notes (Claude, Anthropic API, Ollama or any OpenAI-compatible backend)
- Live reload, light/dark theme, mobile layout
- Offline mode and export to a single HTML file

## Quick start

```bash
python3 viewer.py --vault ~/notes --serve
```

The viewer opens at http://localhost:5001. Run it from inside the vault and you can leave out `--vault`.

No vault yet? Create one with the layout below, a `Home.md` and a daily-note template:

```bash
python3 viewer.py --vault ~/notes --init
```

## Common commands

```bash
python3 viewer.py --vault PATH --serve --port 8080     # another port
python3 viewer.py --vault PATH --serve --offline       # no CDN, no chat, strict CSP
python3 viewer.py --vault PATH --serve --no-plugins    # opening someone else's vault
python3 viewer.py --vault PATH --export vault.html     # one file with every note in it
python3 viewer.py --vault PATH --init                  # new vault, or .viewer.json for an existing one
```

## Recommended vault layout

```
my-vault/
├── Home.md          ← opened on start
├── 00-inbox/
├── 01-daily/
├── 10-knowledge/
├── 20-projects/
├── 30-learning/
└── 90-meta/
    └── Szablony/Daily.md   ← template for tools/daily-note.py
```

`--init` creates this in an empty (or missing) folder and never touches existing notes. In a folder that already has
notes it only (re)writes `.viewer.json`. Any folder of `.md` files works; this layout just gets nicer colours and badges.

## Configuration

Optional. Put `viewer.json` (or `.viewer.json`) in the vault, or in a folder up to 4 levels above it.
`--init` generates one from your folders; [`viewer.json`](viewer.json) in this repo is a full example.

```json
{
  "title": "My Second Brain",
  "home": "Home.md",
  "folder_order": ["00-inbox", "01-daily", "10-knowledge", "20-projects"],
  "theme": "system"
}
```

## Chat backend

Picked automatically, first match wins:

1. `KB_API_BASE` (+ optional `KB_API_KEY`, `KB_MODEL`) — any OpenAI-compatible API
2. `ANTHROPIC_API_KEY` — Anthropic API
3. `claude` CLI on `PATH`
4. Ollama on `localhost:11434`

Chat sends the open note to that backend. Use `--offline` to turn it off.

## Tools

```bash
python3 tools/vault-lint.py --vault PATH     # broken links, frontmatter problems
python3 tools/daily-note.py --vault PATH     # create today's daily note from 90-meta/Szablony/Daily.md
```

```bash
python3 tools/kb-tree.py check --vault PATH  # tree: every note linked up to Home, hubs list their notes
python3 tools/kb-tree.py fix --vault PATH    # safe tree fixes, dry run; add --apply to write
```

## Agent skills

Skills for Claude Code, Codex and Antigravity that maintain a vault: daily briefing, add a 1:1 note, consistency check,
tree structure and linkage checks and fixes. One copy of each skill, installed into the vault for every agent:

```bash
python3 tools/install-agent-skills.py --vault PATH
```

See [agents/README.md](agents/README.md).

## Security in short

The server listens on `127.0.0.1` only and has no login. `--host 0.0.0.0` exposes the whole vault to your network.
Plug-ins configured in a vault run as trusted code, so open vaults you didn't write with `--no-plugins`.
An `--export` file contains the full text of every note.

## More

- [docs/reference.md](docs/reference.md) — every feature, config key and security detail
- [docs/note-linking.md](docs/note-linking.md) — which links become graph lines and backlinks
- [docs/plugins.md](docs/plugins.md) — writing plug-ins
- [agents/README.md](agents/README.md) — agent skills for maintaining a vault

Tests: `python3 -m unittest discover tests`. Requires Python 3.10+.

## License

[MIT](LICENSE). The vendored libraries in `vendor/` keep their own licences, MIT and, inside the force-graph bundle, ISC/BSD (see [vendor/README.md](vendor/README.md)).
