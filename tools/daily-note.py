#!/usr/bin/env python3
"""Creates today's daily note from template if it doesn't already exist.

    python3 daily-note.py [--vault PATH]

The vault defaults to the current directory. The note goes to 01-daily/YYYY-MM-DD.md, or to
01-daily/YYYY/YYYY-MM-DD.md when the vault keeps daily notes in year folders (any
01-daily/<4 digits>/ folder exists), built from 90-meta/Szablony/Daily.md with the {{date:...}} placeholders filled in.
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

DAY_PL = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"]
MONTH_PL = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
            "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]


def daily_folder(daily_dir: Path, day: date) -> Path:
    """Year folder when the vault already uses them (01-daily/2026/), else 01-daily itself."""
    if daily_dir.is_dir() and any(p.is_dir() and re.fullmatch(r"\d{4}", p.name) for p in daily_dir.iterdir()):
        return daily_dir / str(day.year)
    return daily_dir


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create today's daily note from the vault template.")
    parser.add_argument("--vault", type=Path, default=Path.cwd(),
                        help="vault root (default: current directory)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    vault = args.vault.expanduser().resolve()
    if not vault.is_dir():
        print(f"Vault not found: {vault}", file=sys.stderr)
        return 1

    daily_dir = vault / "01-daily"
    template = vault / "90-meta" / "Szablony" / "Daily.md"

    today = date.today()
    daily_dir = daily_folder(daily_dir, today)
    target = daily_dir / f"{today.isoformat()}.md"

    if target.exists():
        print(f"Already exists: {target.relative_to(vault)}")
        return 0

    if not template.is_file():
        print(f"Template not found: {template.relative_to(vault)}", file=sys.stderr)
        return 1

    date_long = f"{DAY_PL[today.weekday()]}, {today.day} {MONTH_PL[today.month - 1]} {today.year}"

    content = template.read_text(encoding="utf-8")
    content = content.replace("{{date:YYYY-MM-DD}}", today.isoformat())
    content = content.replace("{{date:dddd, D MMMM YYYY}}", date_long)

    daily_dir.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    print(f"Created: {target.relative_to(vault)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
