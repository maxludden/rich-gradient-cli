"""Tests for the plain-text ``--help`` helpers in ``scripts/generate_command_svgs.py``."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "generate_command_svgs.py"


def load_script() -> ModuleType:
    """Import the script as a module (``scripts/`` is not a package)."""
    spec = importlib.util.spec_from_file_location("generate_command_svgs", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gen = load_script()


def test_replace_between_markers_swaps_only_the_block() -> None:
    text = f"intro\n{gen.HELP_START}\nold\nstuff\n{gen.HELP_END}\noutro\n"
    result = gen.replace_between_markers(text, "new\n")
    assert result == f"intro\n{gen.HELP_START}\nnew\n{gen.HELP_END}\noutro\n"
    assert gen.replace_between_markers(result, "new\n") == result  # idempotent


def test_replace_between_markers_needs_both_markers() -> None:
    with pytest.raises(ValueError, match="not found"):
        gen.replace_between_markers("no markers here", "x")
    with pytest.raises(ValueError, match="after"):
        gen.replace_between_markers(f"{gen.HELP_END}\n{gen.HELP_START}\n", "x")


def test_help_markdown_is_a_collapsed_text_block() -> None:
    block = gen.help_markdown("Usage: gradient\n")
    assert block.startswith("<details>") and block.endswith("</details>")
    assert "```text\nUsage: gradient\n```" in block


def test_plain_help_has_no_escapes_and_uses_gradient_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FORCE_COLOR", "1")  # must be ignored
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    text = gen.plain_help()
    assert "\x1b" not in text
    assert "Usage: gradient [OPTIONS]" in text
    assert all(line == line.rstrip() for line in text.splitlines())


def test_readme_has_help_markers() -> None:
    readme = gen.README.read_text(encoding="utf-8")
    assert readme.index(gen.HELP_START) < readme.index(gen.HELP_END)
