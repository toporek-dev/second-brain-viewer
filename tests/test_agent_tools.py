"""Tests for the agent skills and their scripts: tools/kb-tree.py, tools/kb-briefing.py, tools/install-agent-skills.py."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


kb_tree = load("kb-tree")
kb_briefing = load("kb-briefing")
installer = load("install-agent-skills")


def run(mod, *argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = mod.main(list(argv))
    return code, out.getvalue()


def write(root: Path, files: dict) -> None:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def note(type_, up=None, body=""):
    return f"---\ntype: {type_}\n" + (f"up: {up}\n" if up is not None else "") + f"---\n{body}\n"


class TreeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def codes(self):
        code, out = run(kb_tree, "check", "--vault", str(self.root), "--json")
        data = json.loads(out)
        return code, {(f["code"], f["note"]) for f in data["findings"]}

    def test_clean_tree(self):
        write(self.root, {
            "Home.md": note("home", body="[[People]]"),
            "people/People.md": note("index", '"[[Home]]"', "- [[Ann]]"),
            "people/Ann.md": note("person", '"[[People]]"'),
        })
        code, found = self.codes()
        self.assertEqual((code, found), (0, set()))

    def test_findings(self):
        write(self.root, {
            "Home.md": note("home", body="[[People]] [[A]]"),
            "people/People.md": note("index", '"[[Home]]"'),
            "people/Ann.md": note("person", '"[[People]]"'),     # hub doesn't list her
            "people/Bob.md": note("person", "People"),            # bare name
            "people/Cy.md": note("person"),                       # missing, one hub in folder
            "people/Dee.md": note("person", '"[[Nobody]]"'),      # broken
            "x/A.md": note("index", '"[[B]]"'),
            "x/B.md": note("wiedza", '"[[A]]"'),                  # cycle A <-> B
        })
        code, found = self.codes()
        self.assertEqual(code, 1)
        for f in [("hub-missing-child", "people/Ann.md"), ("up-bare", "people/Bob.md"),
                  ("up-missing", "people/Cy.md"), ("up-broken", "people/Dee.md"), ("up-cycle", "x/A.md")]:
            self.assertIn(f, found)

    def test_fix_dry_run_then_apply(self):
        write(self.root, {
            "Home.md": note("home", body="[[People]]"),
            "people/People.md": note("index", '"[[Home]]"', "# People"),
            "people/Bob.md": note("person", "People"),
            "people/Cy.md": note("person"),
        })
        before = {p: p.read_text() for p in self.root.rglob("*.md")}
        code, out = run(kb_tree, "fix", "--vault", str(self.root), "--json")
        self.assertEqual({(e["action"], e["file"]) for e in json.loads(out)["edits"]},
                         {("rewrite-up", "people/Bob.md"), ("insert-up", "people/Cy.md")})
        self.assertEqual(before, {p: p.read_text() for p in self.root.rglob("*.md")})   # dry run wrote nothing

        for _ in range(3):
            run(kb_tree, "fix", "--vault", str(self.root), "--apply")
        self.assertIn('up: "[[People]]"', (self.root / "people/Bob.md").read_text())
        self.assertIn('up: "[[People]]"', (self.root / "people/Cy.md").read_text())
        hub = (self.root / "people/People.md").read_text()
        self.assertIn("- [[Bob]]", hub)
        self.assertIn("- [[Cy]]", hub)
        code, found = self.codes()
        self.assertEqual((code, found), (0, set()))

    def test_templates_are_ignored(self):
        write(self.root, {
            "Home.md": note("home"),
            "90-meta/Szablony/Daily.md": note("daily"),
        })
        self.assertEqual(self.codes(), (0, set()))


class BriefingTests(unittest.TestCase):
    def test_collect(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write(root, {
                "Home.md": note("home"),
                "01-daily/2026-12-14.md": note("daily", body="- [ ] left over\n- [x] done"),
                "p/Proj.md": note("projekt", body="- [ ] late [due:: 2026-12-01]\n- [ ] soon 📅 2026-12-18\n"
                                                    "- [ ] far [due:: 2027-06-01]\n- [ ] closed [due:: 2026-12-01] [state:: done]\n"
                                                    "```\n- [ ] in code [due:: 2026-12-01]\n```"),
                "p/Meet.md": "---\ntype: meeting\ndate: 2026-12-16\n---\n",
            })
            data = kb_briefing.collect(root, date(2026, 12, 15), 7)
        self.assertEqual(data["daily"], {"today": None, "previous": "01-daily/2026-12-14.md"})
        self.assertEqual(data["carried"], ["left over"])
        self.assertEqual([(x["due"], x["overdue"]) for x in data["due"]], [("2026-12-01", True), ("2026-12-18", False)])
        self.assertEqual([x["note"] for x in data["dated"]], ["p/Meet.md"])


class SkillPackageTests(unittest.TestCase):
    def test_every_skill_is_valid_and_portable(self):
        skills = installer.all_skills()                 # raises on a bad frontmatter
        self.assertGreaterEqual(len(skills), 6)
        for name in skills:
            text = (ROOT / "agents" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            for word in ("TodoWrite", "AskUserQuestion", "/mnt/", "/home/"):   # no agent-specific tools or paths
                self.assertNotIn(word, text, f"{name} mentions {word}")
            for script in __import__("re").findall(r"\{\{KB_TOOLS\}\}/([\w-]+\.py)", text):
                self.assertTrue((ROOT / "tools" / script).is_file(), f"{name}: tools/{script} missing")

    def test_plugins_list_existing_skills(self):
        skills = installer.all_skills()
        for p in (ROOT / "agents" / "plugins").iterdir():
            manifest = json.loads((p / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], p.name)
            self.assertTrue(set(manifest["skills"]) <= set(skills))

    def test_install_and_uninstall(self):
        with tempfile.TemporaryDirectory() as d:
            vault = Path(d)
            (vault / "AGENTS.md").write_text("# My rules\n", encoding="utf-8")
            mine = vault / ".claude/skills/add-1on1"
            mine.mkdir(parents=True)
            (mine / "SKILL.md").write_text("mine", encoding="utf-8")
            old = vault / ".agents/skills/kb-fix-tree-linkage"          # installed earlier under an old name
            old.mkdir(parents=True)
            (old / installer.MARKER).touch()
            code, out = run(installer, "--vault", d)
            self.assertEqual(code, 0)
            self.assertFalse(old.exists())                                            # renamed skill cleaned up
            self.assertEqual((mine / "SKILL.md").read_text(), "mine")                 # never overwritten
            for target in (".claude/skills", ".agents/skills", ".agent/skills"):
                skill = (vault / target / "link-fix/SKILL.md").read_text()
                self.assertNotIn("{{KB_TOOLS}}", skill)
                self.assertIn((ROOT / "tools").as_posix(), skill)
            agents_md = (vault / "AGENTS.md").read_text()
            self.assertTrue(agents_md.startswith("# My rules"))
            self.assertIn("daily-briefing", agents_md)
            run(installer, "--vault", d)                                              # idempotent
            self.assertEqual((vault / "AGENTS.md").read_text(), agents_md)

            run(installer, "--vault", d, "--uninstall")
            self.assertFalse((vault / ".agents/skills/daily-briefing").exists())
            self.assertTrue(mine.exists())
            self.assertEqual((vault / "AGENTS.md").read_text().strip(), "# My rules")


if __name__ == "__main__":
    unittest.main()
