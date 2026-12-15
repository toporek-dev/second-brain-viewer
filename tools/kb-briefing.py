#!/usr/bin/env python3
"""Collects the facts for a daily briefing; the agent skill daily-briefing turns them into prose.

    python3 kb-briefing.py [--vault PATH] [--days 7] [--json] [--today YYYY-MM-DD]

Reports, in a fixed order so every agent gets the same input:
  daily     today's daily note (path, exists) and the latest earlier one
  carried   open tasks (`- [ ]`) left in the latest earlier daily note
  due       open tasks anywhere with a due date up to today + --days, overdue first.
            Due dates: Dataview `[due:: 2026-12-15]` or the Tasks plug-in's `📅 2026-12-15`.
            A task with `[state:: done|waived|missed]` counts as closed, like the viewer's overdue marker.
  dated     notes (not daily notes) whose frontmatter `date:` is from today to today + --days: meetings, 1:1s
  changed   notes modified in the last 24 hours (up to 20)

Read-only. Templates and the folders in lint.excluded_dirs are left out, as in tools/kb-tree.py.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import viewer  # noqa: E402

TASK = re.compile(r"^\s*[-*+] \[ \] (.+)$")
DUE = re.compile(r"\[due::\s*(\d{4}-\d{2}-\d{2})\s*\]|📅\s*(\d{4}-\d{2}-\d{2})")
CLOSED = re.compile(r"\[state::\s*(done|waived|missed)\s*\]", re.I)
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FENCE = re.compile(r"^\s*(```|~~~)")


def open_tasks(text: str) -> list[str]:
    out, in_code = [], False
    for line in text.splitlines():
        if FENCE.match(line):
            in_code = not in_code
            continue
        m = None if in_code else TASK.match(line)
        if m and m.group(1).strip() and not CLOSED.search(m.group(1)):
            out.append(m.group(1).strip())
    return out


def collect(vault: Path, today: date, days: int) -> dict:
    viewer.init_config(vault, no_plugins=True)
    cfg = viewer.CONFIG.get("lint") or {}
    excluded = set(cfg.get("excluded_dirs", [".obsidian", "Szablony", "Templates"]))
    idx = viewer.get_index()
    notes = [n for n in idx.notes
             if not any(p in excluded for p in n["path"].split("/")[:-1]) and not idx.is_deprioritised(n["path"])]

    dailies = sorted((n for n in notes if DAY.match(n["name"])), key=lambda n: n["name"])
    todays = next((n["path"] for n in dailies if n["name"] == today.isoformat()), None)
    earlier = [n for n in dailies if n["name"] < today.isoformat()]
    last = earlier[-1] if earlier else None

    horizon = (today + timedelta(days=days)).isoformat()
    due = []
    for n in notes:
        for t in open_tasks(n["text"]):
            m = DUE.search(t)
            d = m and (m.group(1) or m.group(2))
            if d and d <= horizon:
                due.append({"due": d, "overdue": d < today.isoformat(), "task": t, "note": n["path"]})
    due.sort(key=lambda x: (x["due"], x["note"]))

    dated = []
    for n in notes:
        if DAY.match(n["name"]):
            continue
        d = viewer.fm_str(viewer.parse_frontmatter(n["text"]), "date").strip()[:10]
        if DAY.match(d) and today.isoformat() <= d <= horizon:
            dated.append({"date": d, "note": n["path"], "type": n["type"]})
    dated.sort(key=lambda x: (x["date"], x["note"]))

    cutoff = time.time() - 86400
    changed = sorted((n["path"] for n in notes if (vault / n["path"]).stat().st_mtime >= cutoff),
                     key=lambda p: -(vault / p).stat().st_mtime)[:20]

    return {
        "today": today.isoformat(),
        "daily": {"today": todays, "previous": last and last["path"]},
        "carried": open_tasks(last["text"]) if last else [],
        "due": due,
        "dated": dated,
        "changed": changed,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Facts for a daily briefing.")
    ap.add_argument("--vault", type=Path, default=Path.cwd())
    ap.add_argument("--days", type=int, default=7, help="look-ahead for due tasks and dated notes")
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not args.vault.is_dir():
        print(f"Vault not found: {args.vault}", file=sys.stderr)
        return 2
    data = collect(args.vault.resolve(), args.today, args.days)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    print(f"Briefing facts for {data['today']}")
    print(f"  today's note: {data['daily']['today'] or '(none yet)'}; previous: {data['daily']['previous'] or '-'}")
    print(f"  carried over ({len(data['carried'])}):" + "".join(f"\n    - {t}" for t in data["carried"]))
    print(f"  due ({len(data['due'])}):" + "".join(
        f"\n    {'!' if x['overdue'] else ' '} {x['due']} {x['task']}  ({x['note']})" for x in data["due"]))
    print(f"  dated notes ({len(data['dated'])}):" + "".join(
        f"\n    {x['date']} {x['note']}" for x in data["dated"]))
    print(f"  changed in 24h ({len(data['changed'])}):" + "".join(f"\n    {p}" for p in data["changed"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
