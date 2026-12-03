#!/usr/bin/env python3
"""Validate the trading-strategy-review Agent Skill.

Pure standard library. Exit 0 on success, 1 on failure.

Checks:
  1. SKILL.md (exactly that case: Claude Code and case-sensitive file systems
     do not load `skill.md`) exists and opens with a `---` YAML frontmatter block.
  2. The frontmatter `name:` is lowercase letters, digits and single hyphens
     (max 64 chars) and the `description:` is 40-1024 characters.
  3. examples/ contains at least one `.md` file.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_FILE = "SKILL.md"
NAME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MAX_NAME_LEN = 64
MIN_DESCRIPTION_LEN = 40
MAX_DESCRIPTION_LEN = 1024


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    sys.exit(1)


def find_skill(root: Path) -> Path:
    """Return ``root/SKILL.md``, matching the name's case exactly.

    A plain ``is_file()`` check would also accept ``skill.md`` on Windows and
    macOS, where the file system ignores case, and then fail on Linux.
    """
    names = {p.name for p in root.iterdir()}
    if SKILL_FILE not in names:
        wrong = sorted(n for n in names if n.lower() == SKILL_FILE.lower())
        hint = f" (found {wrong[0]}: rename it to {SKILL_FILE})" if wrong else ""
        fail(f"{SKILL_FILE} not found at repo root{hint}")
    return root / SKILL_FILE


def parse_frontmatter(text: str) -> dict[str, str]:
    """Extract a minimal key: value map from a leading `---` fenced block."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fail(f"{SKILL_FILE} does not start with a '---' frontmatter block")

    fields: dict[str, str] = {}
    closed = False
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            closed = True
            break
        if line.startswith((" ", "\t")):
            # Continuation of a multi-line value (plain, `>` or `|` scalar).
            if key is not None and line.strip():
                fields[key] = f"{fields[key]} {line.strip()}".strip()
        elif ":" in line:
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            fields[key] = "" if re.fullmatch(r"[|>][-+0-9]*", value) else value
    if not closed:
        fail(f"{SKILL_FILE} frontmatter block is not closed with '---'")
    return fields


def check_fields(fields: dict[str, str]) -> None:
    """Fail unless `name` and `description` meet the Agent Skills limits."""
    name = fields.get("name", "")
    if not NAME_RE.fullmatch(name) or len(name) > MAX_NAME_LEN:
        fail(
            f"frontmatter 'name:' must be lowercase letters, digits and single hyphens, "
            f"at most {MAX_NAME_LEN} chars (got {name!r})"
        )

    description = fields.get("description", "")
    if not MIN_DESCRIPTION_LEN <= len(description) <= MAX_DESCRIPTION_LEN:
        fail(
            f"frontmatter 'description:' must be {MIN_DESCRIPTION_LEN}-{MAX_DESCRIPTION_LEN} "
            f"chars (got {len(description)})"
        )


def main() -> None:
    skill = find_skill(ROOT)
    fields = parse_frontmatter(skill.read_text(encoding="utf-8"))
    check_fields(fields)

    examples_dir = ROOT / "examples"
    if not examples_dir.is_dir():
        fail("examples/ directory not found")
    md_examples = sorted(examples_dir.glob("*.md"))
    if not md_examples:
        fail("examples/ contains no .md files")

    print(f"OK: {SKILL_FILE} valid")
    print(f"  name        = {fields['name']}")
    print(f"  description  = {len(fields['description'])} chars")
    print(f"  examples/    = {len(md_examples)} markdown file(s)")
    for ex in md_examples:
        print(f"    - {ex.name}")
    sys.exit(0)


if __name__ == "__main__":
    main()
