import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

from validate_skill import check_fields, find_skill, parse_frontmatter  # noqa: E402


class FindSkillTest(unittest.TestCase):
    """Claude Code loads `SKILL.md`; on a case-sensitive disk `skill.md` is never read."""

    def _dir_with(self, filename: str) -> Path:
        root = Path(tempfile.mkdtemp())
        (root / filename).write_text("---\nname: x\n---\n", encoding="utf-8")
        return root

    def test_uppercase_skill_md_is_found(self):
        root = self._dir_with("SKILL.md")
        self.assertEqual(find_skill(root).name, "SKILL.md")

    def test_lowercase_skill_md_is_rejected_even_on_case_insensitive_disks(self):
        with self.assertRaises(SystemExit):
            find_skill(self._dir_with("skill.md"))

    def test_this_repo_ships_uppercase_skill_md(self):
        self.assertIn("SKILL.md", {p.name for p in REPO.iterdir()})
        self.assertNotIn("skill.md", {p.name for p in REPO.iterdir()})


class CheckFieldsTest(unittest.TestCase):
    GOOD = "A description that is comfortably longer than forty characters."

    def test_valid_fields_pass(self):
        check_fields({"name": "trading-strategy-review", "description": self.GOOD})

    def test_bad_names_are_rejected(self):
        for name in ("", "Trading-Review", "trading_review", "-review", "review-", "a" * 65):
            with self.subTest(name=name), self.assertRaises(SystemExit):
                check_fields({"name": name, "description": self.GOOD})

    def test_description_length_limits(self):
        for description in ("too short", "x" * 1025):
            with self.subTest(length=len(description)), self.assertRaises(SystemExit):
                check_fields({"name": "ok", "description": description})


class ParseFrontmatterTest(unittest.TestCase):
    def test_single_line_description(self):
        fields = parse_frontmatter("---\nname: x\ndescription: one line\n---\n")
        self.assertEqual(fields["description"], "one line")

    def test_folded_block_description(self):
        text = "---\nname: x\ndescription: >-\n  first part\n  second part\n---\n"
        self.assertEqual(parse_frontmatter(text)["description"], "first part second part")

    def test_plain_multiline_description(self):
        text = "---\nname: x\ndescription: first part\n  second part\nversion: 1\n---\n"
        fields = parse_frontmatter(text)
        self.assertEqual(fields["description"], "first part second part")
        self.assertEqual(fields["version"], "1")


if __name__ == "__main__":
    unittest.main()
