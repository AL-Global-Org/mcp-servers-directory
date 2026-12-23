"""Registry integrity + CLI smoke tests (pure stdlib, no network)."""

from __future__ import annotations

import json
from pathlib import Path

import data
import report
import main as cli


def test_checked_in_readme_matches_registry():
    readme = Path(report.__file__).with_name("README.md")
    assert readme.read_text(encoding="utf-8") == report.generate() + "\n"


def test_registry_nonempty():
    assert len(data.SERVERS) >= 20


def test_unique_names():
    names = [s.name for s in data.SERVERS]
    assert len(names) == len(set(names)), "duplicate server names"


def test_every_server_has_link_and_category():
    for s in data.SERVERS:
        assert s.repo or s.homepage, f"{s.name} has no repo/homepage"
        assert isinstance(s.category, data.Category)
        assert s.description.strip()
        assert s.maintainer.strip()


def test_report_generates_markdown():
    md = report.generate()
    assert md.startswith("<!-- AUTO-GENERATED")
    assert "# 🔌 MCP Servers Directory" in md
    # every category with members should render a section
    labels = {s.category.label for s in data.SERVERS}
    for label in labels:
        assert f"### {label}" in md


def test_export_json_roundtrips():
    rows = [cli._to_dict(s) for s in data.SERVERS]
    blob = json.dumps(rows)
    back = json.loads(blob)
    assert len(back) == len(data.SERVERS)
    assert all("name" in r and "category" in r for r in back)


def test_cli_search_and_list_build():
    parser = cli.build_parser()
    ns = parser.parse_args(["search", "postgres"])
    assert ns.func is cli.cmd_search
    ns = parser.parse_args(["list", "--official"])
    assert ns.func is cli.cmd_list and ns.official is True


def test_first_party_ecosystem_entries_and_docs():
    import re
    names = {s.name for s in data.SERVERS}
    assert "org-brain-generator" in names
    assert "creative-ai-code-and-styles-directory" in names
    ours = [s for s in data.SERVERS if "teleionlabs.com" in (s.install + s.homepage)]
    assert [s.name for s in ours if "/mcp/v1" in s.install] == ["Teleion Org Brain"], "one server, listed once"
    assert "https://app.teleionlabs.com/mcp/v1" in next(s.install for s in ours if s.name == "Teleion Org Brain")
    assert "Windows-MCP" in names
    assert "Screenpipe" in names
    assert "agent-desktop" in names

    root = Path(report.__file__).resolve().parent
    readme_text = (root / "README.md").read_text(encoding="utf-8")
    skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
    llms_text = (root / "llms.txt").read_text(encoding="utf-8")

    for url in (
        "https://github.com/Amarel-Taylor-Scott/org-brain-generator",
        "https://teleionlabs.com/brain",
        "https://amarel-taylor-scott.github.io/playgrounds/",
        "https://teleionlabs.com/grader",
    ):
        assert url in readme_text

    assert skill_text.startswith("---\nname: mcp-servers-directory\n")
    assert "[README.md](README.md)" in llms_text

    banned_re = re.compile(
        bytes.fromhex(
            "5c6272756c65626f6f5b6b745d5b612d7a5f5d2a7c5c6272756c655b2d5f205d7061636b733f5c62"
            "7c5c62617070726f7665645c732b283f3a6974656d733f7c72756c65733f7c7265636f7264733f7c"
            "636f6e74726f6c733f7c706f6c6963283f3a797c696573297c736f75726365733f7c616e73776572"
            "733f7c66656564295c627c5c626163746976655c732b76657269666965645c732b72756c65733f5c62"
        ).decode("utf-8"),
        re.IGNORECASE,
    )
    for doc_name, content in (("README.md", readme_text), ("SKILL.md", skill_text), ("llms.txt", llms_text)):
        assert chr(0x2014) not in content, f"em-dash found in {doc_name}"
        assert not banned_re.search(content), f"banned phrase found in {doc_name}"


