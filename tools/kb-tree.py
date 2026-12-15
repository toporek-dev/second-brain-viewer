#!/usr/bin/env python3
"""Tree checks for a vault: is every note hung under Home by one `up:` link, and do hubs list their notes?

    python3 kb-tree.py check [--vault PATH] [--json]            # report, exit 1 if any error
    python3 kb-tree.py fix   [--vault PATH] [--json] [--apply]  # plan safe fixes; --apply writes them

The agent skills in agents/skills/ call this so Claude, Codex and agy all get the same findings. The rules follow
docs/note-linking.md and use the viewer's own resolver (VaultIndex), so "broken" means what the graph shows.

Findings (severity code: detail):
  error  no-home            no note has type: home
  error  up-missing         a note (other than the exempt types) has no `up:`
  error  up-broken          `up:` holds a link that resolves to no note
  error  up-bare            `up:` is a bare name, not a wikilink (fixable when that note exists)
  error  up-cycle           following `up:` comes back to the same note
  warn   up-multiple        `up:` resolves to more than one note (a tree has one parent; the first one is used)
  warn   unrooted           this note's `up:` is fine, but its chain stops before Home (at the note given)
  warn   hub-missing-child  a hub (type in hub_types) is the note's parent but does not link to it (fixable)
  warn   folder-no-hub      a top-level folder holds notes but none of type: index
  info   groups             the link graph has more than one separate group

Safe fixes (`fix`): up-bare -> `up: "[[Name]]"`; hub-missing-child -> a `- [[Note]]` line appended to the hub;
up-missing -> `up: "[[Hub]]"` when the note's folder (or the nearest folder above) has exactly one type: index note.
Everything else is left for a person. Nothing is written without --apply.

Config: the optional "lint" key of the vault's viewer config (the same one tools/vault-lint.py reads):
    "lint": {"excluded_dirs": [...], "excluded_files": [...],
             "hub_types": ["home", "index"], "tree_exempt_types": ["home"]}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import viewer  # noqa: E402

DEFAULT_EXCLUDED_DIRS = {".obsidian", "Szablony", "Templates"}
DEFAULT_EXCLUDED_FILES = {"README.md"}
SEVERITY_ORDER = {"error": 0, "warn": 1, "info": 2}
_UP_LINE = re.compile(r"^up[ \t]*:[ \t]*(.*?)[ \t]*$", re.M)


class Tree:
    def __init__(self, vault: Path) -> None:
        self.vault = vault.resolve()
        viewer.init_config(self.vault, no_plugins=True)
        cfg = viewer.CONFIG.get("lint") or {}
        self.excluded_dirs = set(cfg.get("excluded_dirs", DEFAULT_EXCLUDED_DIRS))
        self.excluded_files = set(cfg.get("excluded_files", DEFAULT_EXCLUDED_FILES))
        self.hub_types = set(cfg.get("hub_types", ["home", "index"]))
        self.exempt_types = set(cfg.get("tree_exempt_types", ["home"]))
        self.idx = viewer.get_index()
        self.notes = {n["path"]: n for n in self.idx.notes if not self.excluded(n["path"])}
        self.fm = {p: viewer.parse_frontmatter(n["text"]) for p, n in self.notes.items()}
        self.parent: dict[str, str] = {}         # note -> resolved parent (first resolving up link)

    def excluded(self, rel: str) -> bool:
        parts = rel.split("/")
        return parts[-1] in self.excluded_files or any(p in self.excluded_dirs for p in parts[:-1]) \
            or self.idx.is_deprioritised(rel)

    def type_of(self, rel: str) -> str:
        return viewer.fm_str(self.fm[rel], "type").strip()

    def check(self) -> list[dict]:
        out: list[dict] = []

        def add(sev, code, note, detail="", fix=None):
            out.append({"severity": sev, "code": code, "note": note, "detail": detail, **({"fix": fix} if fix else {})})

        homes = [p for p in self.notes if self.type_of(p) == "home"]
        if not homes:
            add("error", "no-home", "", "no note has type: home")

        for rel in self.notes:
            if self.type_of(rel) in self.exempt_types:
                continue
            fm = self.fm[rel]
            raw = fm.get("up")
            items = [str(x).strip() for x in (raw if isinstance(raw, list) else [raw] if raw is not None else [])
                     if str(x).strip()]
            if not items:
                add("error", "up-missing", rel, "no up: in the frontmatter", self._hub_for(rel))
                continue
            links = viewer.frontmatter_links(items)
            targets = [t for t in (self.idx.resolve(x) for x in links) if t and t != rel]
            if targets:
                self.parent[rel] = targets[0]
                if len(set(targets)) > 1:
                    add("warn", "up-multiple", rel, "up: resolves to " + ", ".join(sorted(set(targets))))
            elif links:
                add("error", "up-broken", rel, f"up: {', '.join(links)} resolves to no note")
            else:
                hit = self.idx.resolve(items[0])
                add("error", "up-bare", rel, f"up: {items[0]} is not a link",
                    {"kind": "up-bare", "target": items[0]} if hit else None)

        out += self._chains(homes)

        for rel, parent in self.parent.items():
            if parent in self.notes and self.type_of(parent) in self.hub_types \
                    and rel not in self.idx.out_links.get(parent, set()):
                add("warn", "hub-missing-child", rel, f"hub {parent} does not link to it",
                    {"kind": "hub-missing-child", "hub": parent})

        for folder in sorted({p.split("/")[0] for p in self.notes if "/" in p}):
            members = [p for p in self.notes if p.startswith(folder + "/")]
            if not any(self.type_of(p) == "index" for p in members):
                add("warn", "folder-no-hub", folder, f"{len(members)} notes, none of type: index")

        groups = self.groups()
        if len(groups) > 1:
            add("info", "groups", "", f"{len(groups)} separate groups; largest has {len(groups[0])} notes")

        out.sort(key=lambda f: (SEVERITY_ORDER[f["severity"]], f["code"], f["note"]))
        return out

    def groups(self) -> list[list[str]]:
        """Connected groups of the link graph among the checked notes (templates and excluded notes left out)."""
        adj: dict[str, set] = {p: set() for p in self.notes}
        for p in self.notes:
            for t in self.idx.out_links.get(p, set()):
                if t in adj:
                    adj[p].add(t)
                    adj[t].add(p)
        seen, groups = set(), []
        for start in adj:
            if start in seen:
                continue
            seen.add(start)
            stack, group = [start], []
            while stack:
                x = stack.pop()
                group.append(x)
                stack += [y for y in adj[x] - seen if not seen.add(y)]
            groups.append(sorted(group))
        return sorted(groups, key=lambda g: (-len(g), g[0]))

    def _chains(self, homes: list[str]) -> list[dict]:
        out, seen_cycle = [], set()
        for rel in self.parent:
            path, cur = [rel], rel
            while cur in self.parent:
                cur = self.parent[cur]
                if cur in path:
                    loop = path[path.index(cur):]
                    key = frozenset(loop)
                    if key not in seen_cycle:
                        seen_cycle.add(key)
                        out.append({"severity": "error", "code": "up-cycle", "note": min(loop),
                                    "detail": " -> ".join(loop + [cur])})
                    break
                path.append(cur)
            else:
                if cur not in homes and cur != rel and cur in self.notes:
                    out.append({"severity": "warn", "code": "unrooted", "note": rel,
                                "detail": f"chain stops at {cur}, not at Home"})
        return out

    def _hub_for(self, rel: str):
        """The single type: index note in the note's folder or the nearest folder above (not the note itself)."""
        parts = rel.split("/")[:-1]
        while parts:
            folder = "/".join(parts)
            hubs = [p for p in self.notes if p != rel and p.rsplit("/", 1)[0] == folder and self.type_of(p) == "index"]
            if len(hubs) == 1:
                return {"kind": "up-missing", "hub": hubs[0]}
            if hubs:
                return None                                    # ambiguous: leave it to a person
            parts.pop()
        return None

    def link_to(self, rel: str) -> str:
        """Shortest wikilink text that resolves to `rel`: the bare name if it is unique, else the path."""
        name = rel.rsplit("/", 1)[-1][:-3]
        return name if self.idx.resolve(name) == rel else rel[:-3]

    def plan(self, findings: list[dict]) -> list[dict]:
        edits = []
        for f in findings:
            fx = f.get("fix")
            if not fx or (fx["kind"] == "up-missing" and viewer.frontmatter_block(self.notes[f["note"]]["text"]) is None):
                continue
            if fx["kind"] == "up-bare":
                edits.append({"file": f["note"], "action": "rewrite-up",
                              "line": f'up: "[[{fx["target"]}]]"'})
            elif fx["kind"] == "up-missing":
                edits.append({"file": f["note"], "action": "insert-up",
                              "line": f'up: "[[{self.link_to(fx["hub"])}]]"'})
            elif fx["kind"] == "hub-missing-child":
                edits.append({"file": fx["hub"], "action": "append-child",
                              "line": f"- [[{self.link_to(f['note'])}]]"})
        return edits

    def apply(self, edits: list[dict]) -> None:
        for e in edits:
            p = self.vault / e["file"]
            text = p.read_text(encoding="utf-8")
            nl = "\r\n" if "\r\n" in text else "\n"
            text = text.replace("\r\n", "\n")
            if e["action"] == "append-child":
                text = text.rstrip("\n") + "\n" + e["line"] + "\n"
            else:
                end = text.index("\n---", 3)                  # the closing --- of the frontmatter
                head, rest = text[:end], text[end:]
                if e["action"] == "rewrite-up":
                    head = _UP_LINE.sub(lambda _: e["line"], head, count=1)
                else:
                    head = head + "\n" + e["line"]
                text = head + rest
            p.write_text(text.replace("\n", nl), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Tree structure and linkage checks for a vault.")
    ap.add_argument("command", choices=["check", "fix"])
    ap.add_argument("--vault", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true", help="machine-readable output (for agent skills)")
    ap.add_argument("--apply", action="store_true", help="fix: write the planned edits")
    args = ap.parse_args(argv)
    if not args.vault.is_dir():
        print(f"Vault not found: {args.vault}", file=sys.stderr)
        return 2

    tree = Tree(args.vault)
    findings = tree.check()
    errors = sum(f["severity"] == "error" for f in findings)

    if args.command == "check":
        if args.json:
            print(json.dumps({"notes": len(tree.notes), "errors": errors, "findings": findings},
                             ensure_ascii=False, indent=1))
        else:
            print(f"kb-tree: {len(tree.notes)} notes, {errors} errors, {len(findings) - errors} other findings")
            for f in findings:
                print(f"  {f['severity']:5} {f['code']:18} {f['note'] or '-'}  {f['detail']}")
        return 1 if errors else 0

    edits = tree.plan(findings)
    if args.apply:
        tree.apply(edits)
    if args.json:
        print(json.dumps({"applied": args.apply, "edits": edits}, ensure_ascii=False, indent=1))
    else:
        verb = "Applied" if args.apply else "Would apply (dry run, add --apply)"
        print(f"{verb}: {len(edits)} edit(s)")
        for e in edits:
            print(f"  {e['action']:13} {e['file']}: {e['line']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
