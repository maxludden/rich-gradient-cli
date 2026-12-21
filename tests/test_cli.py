"""End-to-end tests for the ``gradient`` command."""

import json
from pathlib import Path

import pytest
from typer.main import get_command
from typer.testing import CliRunner

from rich_gradient_cli import VERSION, app

runner = CliRunner()


def run(*args: str, input: str | None = None):  # noqa: A002
    return runner.invoke(app, list(args), input=input)


def test_version() -> None:
    result = run("--version")
    assert result.exit_code == 0 and VERSION in result.output


def test_no_duplicate_option_strings() -> None:
    """Every option string is declared exactly once."""
    command = get_command(app)
    seen: list[str] = []
    for param in command.params:
        # Not isinstance(click.Option): Typer 0.26+ uses its own vendored copy of Click.
        if param.param_type_name == "option":
            seen.extend(param.opts + param.secondary_opts)
    assert len(seen) == len(set(seen))
    assert command.context_settings["help_option_names"] == ["--help"]
    assert {"-h", "-t", "-p", "-u", "-a", "-d", "-S", "-v"} <= set(seen)


def test_text() -> None:
    result = run("Hello [b]world[/b]", "--colors", "red,blue")
    assert result.exit_code == 0 and "Hello world" in result.output


def test_no_markup() -> None:
    result = run("[b]x[/b]", "--no-markup")
    assert "[b]x[/b]" in result.output


def test_bad_markup_exit_code() -> None:
    result = run("[/nope]")
    assert result.exit_code == 1


def test_markdown_panel_stdin() -> None:
    result = run("-", "--markdown", "--panel", "rounded", "--title", "T", input="# Head\n")
    assert result.exit_code == 0 and "Head" in result.output and "╭" in result.output


def test_rule() -> None:
    result = run("--rule", "Title", "--colors", "cyan,magenta")
    assert result.exit_code == 0 and "Title" in result.output


def test_json_and_invalid_json() -> None:
    assert "alpha" in run("-", "--json", input='{"alpha": 1}').output
    assert run("-", "--json", input="{").exit_code == 1


def test_csv_escapes_markup() -> None:
    result = run("-", "--csv", input="a,b\n1,[bold]x\n")
    assert result.exit_code == 0 and "[bold]x" in result.output


def test_csv_empty() -> None:
    assert run("-", "--csv", input="").exit_code == 1


def test_syntax_file(tmp_path: Path) -> None:
    path = tmp_path / "a.py"
    path.write_text("print('hi')\nx = 1\n", encoding="utf-8")
    result = run(str(path), "-n", "-h", "1")
    assert result.exit_code == 0 and "print" in result.output and "x = 1" not in result.output


def test_tree_directory(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "f.txt").write_text("x", encoding="utf-8")
    result = run("--tree", str(tmp_path))
    assert result.exit_code == 0 and "sub/" in result.output and "f.txt" in result.output


def test_columns() -> None:
    result = run("-", "--columns", input="one\ntwo\nthree\n")
    assert result.exit_code == 0 and "three" in result.output


def test_spectrum_outputs() -> None:
    result = run("--spectrum", "--spectrum-output", "hex")
    assert result.exit_code == 0 and "#" in result.output
    assert len([line for line in result.output.splitlines() if line.startswith("#")]) == 17
    result = run("--spectrum", "--hues", "7", "--spectrum-output", "hex")
    assert len([line for line in result.output.splitlines() if line.startswith("#")]) == 7


def test_exports(tmp_path: Path) -> None:
    svg, html = tmp_path / "o.svg", tmp_path / "o.html"
    result = run("hi", "--export-svg", str(svg), "--export-html", str(html))
    assert result.exit_code == 0
    assert svg.read_text().startswith("<svg") and "<html" in html.read_text().lower()


@pytest.mark.parametrize(
    "args",
    [
        ["x", "--markdown", "--json"],
        ["x", "--animate", "--export-svg", "o.svg"],
        ["x", "-h", "1", "-t", "1"],
        ["x", "-l", "-r"],
        ["x", "-L", "-R"],
        ["x", "--padding", "1,2,3"],
        ["x", "--highlight-word", "bad"],
        ["x", "--style", "not-a-style-$$"],
        ["x", "--colors", "notacolor,red"],
        ["x", "--bgcolors", "zzz"],
        ["x", "--highlight-word", "x=notastyle"],
        ["x", "--highlight-regex", "[=red"],
        ["x", "--highlight-regex", "x=boldd"],
        ["x", "-u", "--rule-style", "not-a-style-$$"],
        ["x", "-u", "--rule-char", "ab"],
    ],
)
def test_usage_errors_exit_2(args: list[str]) -> None:
    assert run(*args).exit_code == 2


def test_missing_file_is_literal_and_directory_errors(tmp_path: Path) -> None:
    assert run(str(tmp_path)).exit_code == 1


def test_animate_falls_back_when_not_a_terminal() -> None:
    result = run("hi", "--animate", "--duration", "1")
    assert result.exit_code == 0 and "hi" in result.output


def test_panel_none_means_no_panel() -> None:
    result = run("hi", "--panel", "none")
    assert result.exit_code == 0 and "╭" not in result.output


def test_print_flag_forces_markup_text(tmp_path: Path) -> None:
    path = tmp_path / "a.py"
    path.write_text("[b]x[/b]\n", encoding="utf-8")
    result = run(str(path), "--print")
    assert result.exit_code == 0 and "x" in result.output and "[b]" not in result.output


def test_rst_auto_detected(tmp_path: Path) -> None:
    path = tmp_path / "doc.rst"
    path.write_text("Title\n=====\n\nSome *emphasis* text.\n", encoding="utf-8")
    result = run(str(path))
    assert result.exit_code == 0 and "Title" in result.output and "emphasis" in result.output


def test_rst_flag_from_stdin() -> None:
    assert "Heading" in run("-", "--rst", input="Heading\n=======\n").output


def test_ipynb_auto_detected(tmp_path: Path) -> None:
    notebook = {
        "metadata": {"kernelspec": {"language": "python"}},
        "cells": [
            {"cell_type": "markdown", "source": ["# Heading"]},
            {
                "cell_type": "code",
                "execution_count": 1,
                "source": ["print('hi')"],
                "outputs": [{"output_type": "stream", "name": "stdout", "text": ["hi\n"]}],
            },
        ],
    }
    path = tmp_path / "nb.ipynb"
    path.write_text(json.dumps(notebook), encoding="utf-8")
    result = run(str(path))
    assert result.exit_code == 0
    assert "Heading" in result.output and "print" in result.output


def test_ipynb_invalid_notebook(tmp_path: Path) -> None:
    path = tmp_path / "bad.ipynb"
    path.write_text("not json", encoding="utf-8")
    assert run(str(path)).exit_code == 1


def test_inspect_dotted_path_and_expression() -> None:
    assert "Console" in run("rich.console.Console", "--inspect").output
    assert "list" in run("[1, 2, 3]", "--inspect").output


def test_inspect_bad_expression() -> None:
    assert run("no_such_thing_xyz", "--inspect").exit_code == 1


def test_max_width_and_width_accepted() -> None:
    assert run("hello world", "-W", "20").exit_code == 0
    assert run("hello world", "-w", "20").exit_code == 0


def test_width_and_max_width_both_applied() -> None:
    """--max-width clamps --width instead of being ignored."""
    result = run("-w", "120", "-W", "20", "--rule", "x")
    assert result.exit_code == 0
    assert max(len(line) for line in result.output.splitlines()) <= 20


def test_export_missing_directory_checked_before_render(tmp_path: Path) -> None:
    """A bad export destination is a usage error and prints nothing first."""
    result = run("hi", "--export-svg", str(tmp_path / "nope" / "x.svg"))
    assert result.exit_code == 2
    assert "hi" not in result.output.split("Error")[0]


def test_ignored_option_warns() -> None:
    """Options that do nothing in the chosen mode produce a warning."""
    result = run("hello", "--head", "1")
    assert result.exit_code == 0
    assert "ignored" in result.output


def test_export_to_directory_is_usage_error(tmp_path: Path) -> None:
    """Exporting onto an existing directory fails before anything is rendered."""
    result = run("hi", "--export-svg", str(tmp_path))
    assert result.exit_code == 2 and "hi" not in result.stdout


def test_css_and_short_hex_colors_are_valid() -> None:
    """CSS names and #abc shorthand pass validation."""
    assert run("hi", "--colors", "tomato,#abc,rebeccapurple").exit_code == 0


@pytest.mark.parametrize(
    ("args", "warned"),
    [
        (["x", "--title", "T"], True),
        (["x", "--title", "T", "--panel", "rounded"], False),
        (["x", "-u", "--title", "T"], False),
        (["x", "-u", "--panel", "rounded"], True),
    ],
)
def test_ignored_title_and_panel_warn(args: list[str], warned: bool) -> None:
    """--title without a panel, and --panel on a rule, warn that they are ignored."""
    result = run(*args)
    assert result.exit_code == 0
    assert ("Warning:" in result.stderr) is warned


def test_border_only_keeps_content_colors() -> None:
    """--border-only leaves the panel content's own markup colors untouched."""
    result = run("plain [red]red[/red]", "--panel", "rounded", "--border-only",
                 "--colors", "blue,cyan", "--force-terminal", "-w", "30")
    assert result.exit_code == 0
    assert "\x1b[31mr" in result.stdout


def test_border_only_without_panel_warns() -> None:
    result = run("hi", "--border-only")
    assert result.exit_code == 0 and "--border-only" in result.stderr


def test_inspect_uses_gradient_inspect_and_panel_options() -> None:
    """--inspect renders rich-gradient's report and honors --panel/--title."""
    result = run("str", "--inspect", "--panel", "heavy", "--title", "Strings", "-w", "60")
    assert result.exit_code == 0
    assert "Strings" in result.stdout and "┏" in result.stdout


@pytest.mark.parametrize(
    ("flag", "expected"),
    [(None, "center"), ("-l", "left"), ("-r", "right")],
)
def test_rule_title_centered_by_default(flag: str | None, expected: str) -> None:
    """Rule titles are centered like Rich's Rule unless -l/-r is given."""
    args = ["Title", "-u", "-w", "30", "-d", "0"] + ([flag] if flag else [])
    line = run(*args).stdout.splitlines()[0]
    before, after = line.split("Title")
    if expected == "center":
        assert abs(len(before) - len(after)) <= 1
    elif expected == "left":
        assert before.strip() == ""
    else:
        assert after.strip() == ""


def test_colored_panel_style_colors_the_border() -> None:
    """A foreground color in --panel-style is used for the border, not replaced."""
    result = run("hi", "--panel", "rounded", "-S", "red", "--colors", "blue,cyan",
                 "--force-terminal", "-w", "12")
    assert result.exit_code == 0
    top = result.stdout.splitlines()[0]
    assert top.startswith("\x1b[31m╭") and "\x1b[34m" not in top


def test_usage_stdin() -> None:
    """--usage formats piped --help output."""
    help_text = "Usage: tool [-v]\n\nOptions:\n  -v, --verbose   Be loud\n"
    result = runner.invoke(app, ["--usage", "-"], input=help_text)
    assert result.exit_code == 0, result.output
    assert "--verbose" in result.output and "Be loud" in result.output


def test_usage_conflicts_with_other_modes() -> None:
    """--usage is a renderable flag like the others."""
    result = runner.invoke(app, ["--usage", "--markdown", "-"], input="x")
    assert result.exit_code == 2


def test_terminal_output_unpadded_by_default() -> None:
    """Plain terminal output isn't padded unless --padding is given."""
    assert run("hello").stdout.splitlines()[0] == "hello"
    assert run("hello", "-d", "1,2").stdout.splitlines()[1] == "  hello  "


def test_usage_padded_by_default() -> None:
    """--usage output is padded (1, 2) by default."""
    lines = run("--usage", "-", input="Usage: tool [-v]\n").stdout.splitlines()
    assert lines[0].strip() == "" and lines[1].startswith("  Usage:")


@pytest.mark.parametrize(
    ("args", "padded"),
    [([], True), (["-d", "0"], False), (["--usage"], False)],
)
def test_svg_export_padding(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: list[str], padded: bool) -> None:
    """SVG exports get (1, 2) padding unless --padding is given; --usage isn't padded twice."""
    import rich_gradient_cli.cli as cli_module

    seen: dict[str, object] = {}

    def fake_export(renderable: object, **kwargs: object) -> None:
        seen.update(kwargs)

    monkeypatch.setattr(cli_module, "export_renderable", fake_export)
    source = "Usage: tool [-v]\n" if "--usage" in args else "hello"
    result = run("-", *args, "--export-svg", str(tmp_path / "a.svg"), input=source)
    assert result.exit_code == 0, result.output
    assert (seen["svg_padding"] is not None) is padded
