#!/usr/bin/env python3
"""Installs the agent skills in agents/skills/ into a vault for Claude Code, Codex and Antigravity (agy).

    python3 install-agent-skills.py --vault PATH                       # every skill, every agent
    python3 install-agent-skills.py --vault PATH --agents claude,codex  # some agents
    python3 install-agent-skills.py --vault PATH --plugin kb-maintenance
    python3 install-agent-skills.py --vault PATH --skills add-1on1,daily-briefing
    python3 install-agent-skills.py --vault PATH --uninstall
    python3 install-agent-skills.py --list

One source, many agents. A skill is a folder with a SKILL.md (Agent Skills format: `name` + `description`
frontmatter, Markdown body), which all three agents read. Each one is copied to the agent's skills folder from
agents/targets.json, with {{KB_TOOLS}} replaced by this repo's tools/ path. The skills then call the same Python
scripts, so every agent gets the same findings. A list of the skills also goes into a marked block in the vault's
AGENTS.md, for agents that read AGENTS.md but have no skill support.

Every installed folder holds a `.kb-installed` marker. The installer never overwrites or removes a folder
without one, so a skill you wrote yourself under the same name is safe. Re-run it after a `git pull` here.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / "agents"
SKILLS = AGENTS_DIR / "skills"
MARKER = ".kb-installed"
BLOCK_START, BLOCK_END = "<!-- kb-skills:start -->", "<!-- kb-skills:end -->"
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
TEXT_SUFFIXES = {".md", ".txt", ".json", ".py", ".sh"}


def skill_meta(folder: Path) -> dict:
    """name and description from a SKILL.md's frontmatter; raises ValueError if they are missing or wrong."""
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError(f"{folder.name}: SKILL.md has no frontmatter")
    meta = dict(re.findall(r"^(name|description):[ \t]*(.+)$", m.group(1), re.M))
    if meta.get("name") != folder.name or not NAME_RE.match(folder.name):
        raise ValueError(f"{folder.name}: frontmatter name must equal the folder name (lowercase, digits, -)")
    if not meta.get("description"):
        raise ValueError(f"{folder.name}: SKILL.md needs a description")
    return meta


def all_skills() -> dict[str, dict]:
    return {f.name: skill_meta(f) for f in sorted(SKILLS.iterdir()) if (f / "SKILL.md").is_file()}


def targets() -> dict[str, dict]:
    return json.loads((AGENTS_DIR / "targets.json").read_text(encoding="utf-8"))


def install_one(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    for f in dest.rglob("*"):
        if f.is_file() and f.suffix in TEXT_SUFFIXES:
            f.write_text(f.read_text(encoding="utf-8").replace("{{KB_TOOLS}}", (ROOT / "tools").as_posix()),
                         encoding="utf-8")
    (dest / MARKER).write_text("Installed by second-brain-viewer/tools/install-agent-skills.py; "
                               "re-run it to update, --uninstall to remove.\n", encoding="utf-8")


def write_agents_md(vault: Path, skills: dict[str, dict]) -> None:
    f = vault / "AGENTS.md"
    text = f.read_text(encoding="utf-8") if f.exists() else ""
    if skills:
        lines = [BLOCK_START, "## Knowledge-base skills", "",
                 "Each skill's full instructions are in `<skills folder>/<name>/SKILL.md` "
                 "(`.claude/skills`, `.agents/skills` or `.agent/skills`). Read it before doing the task.", ""]
        lines += [f"- **{n}**: {m['description']}" for n, m in skills.items()]
        block = "\n".join(lines + [BLOCK_END])
    else:
        block = ""
    pat = re.compile(re.escape(BLOCK_START) + r".*?" + re.escape(BLOCK_END) + r"\n?", re.S)
    if pat.search(text):
        text = pat.sub(lambda _: block + ("\n" if block else ""), text)
    elif block:
        text = (text.rstrip("\n") + "\n\n" if text.strip() else "") + block + "\n"
    if text.strip():
        f.write_text(text, encoding="utf-8")
    elif f.exists():
        f.unlink()                                       # we created it and nothing else is in it


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Install the knowledge-base agent skills into a vault.")
    ap.add_argument("--vault", type=Path)
    ap.add_argument("--agents", help="comma-separated, from agents/targets.json (default: all)")
    ap.add_argument("--skills", help="comma-separated skill names (default: all)")
    ap.add_argument("--plugin", help="install the skills listed in agents/plugins/<name>/plugin.json")
    ap.add_argument("--uninstall", action="store_true", help="remove the installed skills and the AGENTS.md block")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--list", action="store_true", help="list skills, plugins and agents, then exit")
    args = ap.parse_args(argv)

    try:
        available = all_skills()
    except ValueError as e:
        print(f"Bad skill: {e}", file=sys.stderr)
        return 2
    tg = targets()
    if args.list:
        print("Skills:\n" + "\n".join(f"  {n}" for n in available))
        print("Plugins:\n" + "\n".join(f"  {p.name}" for p in sorted((AGENTS_DIR / "plugins").iterdir())))
        print("Agents:\n" + "\n".join(f"  {a:7} -> {t['skills_dir']}" for a, t in tg.items()))
        return 0
    if not args.vault or not args.vault.is_dir():
        print("--vault PATH (an existing folder) is required", file=sys.stderr)
        return 2
    vault = args.vault.expanduser().resolve()

    agents = args.agents.split(",") if args.agents else list(tg)
    unknown = [a for a in agents if a not in tg]
    names = list(available)
    if args.plugin:
        names = json.loads((AGENTS_DIR / "plugins" / args.plugin / "plugin.json").read_text(encoding="utf-8"))["skills"]
    if args.skills:
        names = args.skills.split(",")
    unknown += [n for n in names if n not in available]
    if unknown:
        print(f"Unknown: {', '.join(unknown)} (see --list)", file=sys.stderr)
        return 2

    for agent in agents:
        base = vault / tg[agent]["skills_dir"]
        for name in names:
            dest = base / name
            if dest.exists() and not (dest / MARKER).exists():
                print(f"  skip   {dest.relative_to(vault)}: not installed by this tool, left alone")
                continue
            if args.uninstall:
                if dest.exists():
                    print(f"  remove {dest.relative_to(vault)}")
                    if not args.dry_run:
                        shutil.rmtree(dest)
                continue
            print(f"  {'update' if dest.exists() else 'add':6} {dest.relative_to(vault)}")
            if not args.dry_run:
                install_one(SKILLS / name, dest)
        # a skill we installed earlier that no longer exists here (renamed or deleted): remove it
        for stale in sorted(base.glob(f"*/{MARKER}")) if base.is_dir() else []:
            if stale.parent.name not in available:
                print(f"  remove {stale.parent.relative_to(vault)} (no longer in agents/skills)")
                if not args.dry_run:
                    shutil.rmtree(stale.parent)

    if not args.dry_run:
        # the AGENTS.md block lists what is installed for any agent now, so a partial uninstall keeps the rest
        installed = {n: m for n, m in available.items()
                     if any((vault / t["skills_dir"] / n / MARKER).exists() for t in tg.values())}
        write_agents_md(vault, installed)
        print(f"✓ AGENTS.md lists {len(installed)} skill(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
