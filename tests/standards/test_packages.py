"""Check local installation units and the portable Go topic index."""
from pathlib import Path
import re
import shutil
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
NAMES = ("go-backend-standards", "standards-resource-review", "standards-system-creator")


def check_map(root):
    index = (root / "TOPICS.md").read_text()
    rows = re.findall(r"^\| (GO-[A-Z-]+) \| .*?\]\((.*?)\) \| (.*?) \|$", index, re.M)
    topics = {key for key, _, _ in rows}
    links = {link for _, link, _ in rows}
    if not rows or len(rows) != len(topics) or len(rows) != len(links):
        raise ValueError("missing or duplicate topics")
    for _, _, related in rows:
        for key in filter(None, related.split(", ")):
            if "GO-" + key not in topics:
                raise ValueError(f"unknown related topic {key}")

    sections = set()
    rules = {}
    for path in (root / "standards").glob("*.md"):
        body = re.sub(r"```.*?```", "", path.read_text(), flags=re.S)
        for section in body.split("\n## ")[1:]:
            heading, content = section.split("\n", 1)
            anchor = heading.lower().replace(",", "").replace(" ", "-")
            link = f"standards/{path.name}#{anchor}"
            if link in sections:
                raise ValueError(f"ambiguous anchor {link}")
            sections.add(link)
            for item in re.split(r"^- ", content, flags=re.M)[1:]:
                if item.startswith("https://"):
                    continue
                ids = re.findall(r"<!-- rule-id: (GO-[A-Z-]+-\d+) -->", item)
                if len(ids) != 1 or ids[0] in rules:
                    raise ValueError(f"missing or duplicate rule in {link}")
                rules[ids[0]] = link
    if links != sections:
        raise ValueError(f"unmapped or stale sections {links ^ sections}")
    owners = {key: link for key, link, _ in rows}
    for rule, topic in re.findall(r"^\| (GO-[A-Z-]+-\d+) \| (GO-[A-Z-]+) \|", index, re.M):
        if rules[rule] != owners[topic]:
            raise ValueError(f"incorrect lookup for {rule}")
    return len(sections), len(rules)


class StandardsTests(unittest.TestCase):
    def test_packages(self):
        for name in NAMES:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as home:
                root = shutil.copytree(SKILLS / name, Path(home) / name, symlinks=True)
                self.assertIn(f"\nname: {name}\n", (root / "SKILL.md").read_text())
                self.assertIn("$" + name, (root / "agents/openai.yaml").read_text())
                for path in root.rglob("*"):
                    self.assertFalse(path.is_symlink(), path)
                    if path.suffix in {".md", ".py", ".yaml"}:
                        self.assertNotRegex(path.read_text(), r"/Users/|/home/[^/ ]+/|[A-Z]:\\Users\\")
                if name == "go-backend-standards":
                    self.assertRegex((root / "VERSION").read_text().strip(), r"^\d+\.\d+\.\d+$")
                    for snippet in ("AGENTS.go-backend", "constitution-go-backend",
                                    "speckit-plan-override", "speckit-tasks-override"):
                        self.assertTrue((root / "templates" / (snippet + ".md")).is_file())
                    print("Go topics and practices:", check_map(root))

    def test_project_verification_instructions(self):
        templates = SKILLS / NAMES[0] / "templates"
        core = (templates.parent / "standards/core-go.md").read_text()
        rule = next(line for line in core.splitlines() if "GO-LAYOUT-001" in line)
        self.assertIn("when generated", rule)
        agents = (templates / "AGENTS.go-backend.md").read_text()
        self.assertNotIn("\ngofmt\n", agents)
        self.assertIn("gofmt -l", agents)
        for phase in ("plan", "tasks"):
            snippet = (templates / f"speckit-{phase}-override.md").read_text()
            for term in ("docs/standards/spec-kit.md", "GO-GATES", "PASS/FAIL/N/A"):
                self.assertIn(term, snippet)

    def test_timeout_owner(self):
        root = SKILLS / NAMES[0] / "standards"
        for profile, alias in (("go-backend", "GO-DATABASE-004"), ("go-json-api", "GO-CRUD-005")):
            text = (root / (profile + ".md")).read_text()
            line = next(line for line in text.splitlines() if alias in line)
            self.assertIn("GO-CONTEXT-003", line)
        self.assertIn("rule-id: GO-CONTEXT-003", (root / "core-go.md").read_text())

    def test_reject_duplicate_and_missing_rule(self):
        with tempfile.TemporaryDirectory() as home:
            root = shutil.copytree(SKILLS / NAMES[0], Path(home) / "go")
            path = root / "standards/core-go.md"
            original = path.read_text()
            for replacement in ("GO-TEST-001", ""):
                path.write_text(original.replace("GO-TEST-003", replacement))
                with self.assertRaisesRegex(ValueError, "missing or duplicate rule"):
                    check_map(root)


if __name__ == "__main__":
    unittest.main()
