"""Tests for the gradient-colored ``--help`` screen."""

import io
import re
import time
from types import SimpleNamespace

import pytest
import typer
import typer.rich_utils as typer_rich_utils
from rich.console import Console
from rich.panel import Panel as RichPanel
from rich.text import Text
from rich_gradient import Panel as GradientPanel
from typer.main import get_command

from typer.testing import CliRunner

from rich_gradient_cli import VERSION, app
from rich_gradient_cli import help as help_module
from rich_gradient_cli.help import (
    DOCS_URL,
    GradientHelpCommand,
    PlainTextGradient,
    epilog_text,
    expand_bare_help_flag,
    gradient_help_panels,
    gradient_plain_text,
    help_colors,
    make_help_panel,
    show_animated_version,
    show_version_banner,
    version_markup,
)

runner = CliRunner()

#: Matches ANSI color (CSI) and hyperlink (OSC 8) escapes.
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\]8;[^\x1b]*\x1b\\")


def strip_ansi(output: str) -> str:
    """Return ``output`` without escapes: Typer forces color under CI (``GITHUB_ACTIONS``)."""
    return ANSI.sub("", output)


#: Matches a truecolor foreground escape and captures its "r;g;b".
TRUECOLOR = re.compile(r"\x1b\[[0-9;]*?38;2;(\d+;\d+;\d+)")


def render_help(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Render ``gradient --help`` on Typer's console (its theme included) in truecolor."""
    monkeypatch.setattr(typer_rich_utils, "FORCE_TERMINAL", True)
    monkeypatch.setattr(typer_rich_utils, "COLOR_SYSTEM", "truecolor")
    monkeypatch.setattr(typer_rich_utils, "MAX_WIDTH", 100)
    console = typer_rich_utils._get_rich_console()
    monkeypatch.setattr(typer_rich_utils, "_get_rich_console", lambda stderr=False: console)
    command = get_command(app)
    with console.capture() as capture, typer.Context(command, info_name="gradient") as ctx:
        command.get_help(ctx)
    return capture.get().splitlines()


def test_main_uses_gradient_help_command() -> None:
    assert isinstance(get_command(app), GradientHelpCommand)


def test_help_panels_have_gradient_borders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GRADIENT_COLORS", "red,blue")
    lines = render_help(monkeypatch)
    plain = [Text.from_ansi(line).plain for line in lines]
    renderable = lines[next(i for i, line in enumerate(plain) if "─ Renderable ─" in line)]
    # Border and title are drawn cell by cell in truecolor, not Typer's dim style.
    assert "\x1b[38;2;" in renderable and "\x1b[2m" not in renderable

def test_plain_help_text_gets_gradient(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GRADIENT_COLORS", "red,blue")
    lines = render_help(monkeypatch)
    option = next(line for line in lines if "--rule" in Text.from_ansi(line).plain)
    # Typer's option name keeps its own bold cyan ...
    assert "\x1b[1;36m-" in option
    # ... while the uncolored description is drawn cell by cell in truecolor.
    help_start = option.index("D\x1b")
    assert len(set(TRUECOLOR.findall(option[help_start:]))) > 3
    description = next(line for line in lines if "Render text, files" in Text.from_ansi(line).plain)
    assert len(set(TRUECOLOR.findall(description))) > 3


def test_plain_text_gradient_keeps_colored_cells() -> None:
    text = Text.assemble(("aaaa", "bold green"), ("bbbb", "dim"))
    console = Console(file=io.StringIO(), force_terminal=True, color_system="truecolor", width=8)
    console.print(PlainTextGradient(text, colors=["red", "blue"]))
    output = console.file.getvalue()  # type: ignore[attr-defined]
    assert "\x1b[1;32ma" in output  # colored cells untouched
    assert re.search(r"\x1b\[2;38;2;[\d;]+mb", output)  # dim cells gain a color, stay dim


def test_gradient_plain_text_restores_console() -> None:
    original = typer_rich_utils._get_rich_console
    with gradient_plain_text(["red", "blue"]):
        assert type(typer_rich_utils._get_rich_console(stderr=True)) is Console
        assert type(typer_rich_utils._get_rich_console()) is not Console
    assert typer_rich_utils._get_rich_console is original


def test_banner_version_digits_are_bold_white() -> None:
    console = Console(file=io.StringIO(), force_terminal=True, color_system="truecolor", width=40)
    show_version_banner(console, ["red", "blue"])
    output = console.file.getvalue()  # type: ignore[attr-defined]
    for digit in {c for c in VERSION if c.isdigit()}:
        assert re.search(rf"\x1b\[1;[\d;]*38;2;255;255;255[\d;]*m{digit}", output)
    assert not re.search(r"\x1b\[1;[\d;]*38;2;255;255;255[\d;]*m\.", output)  # dots keep the gradient
    assert re.search(r"\x1b\[1;38;2;(?!255;255;255)[\d;]+mg", output)  # "gradient" stays a gradient


def test_banner_and_panels_share_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GRADIENT_COLORS", "red,blue")
    banner = next(line for line in render_help(monkeypatch) if "gradient" in Text.from_ansi(line).plain)
    colors = [
        tuple(int(c) for c in rgb.split(";"))
        for rgb in TRUECOLOR.findall(banner)
        if rgb != "255;255;255"  # the bold white version digits
    ]
    assert colors[0][0] > colors[0][2] and colors[-1][2] > colors[-1][0]  # red → blue
    assert all(g < 60 for _, g, _ in colors)  # no rainbow greens


def test_epilog_is_rainbow_docs_link() -> None:
    text = epilog_text(DOCS_URL)
    assert text.plain == DOCS_URL
    console = Console(file=io.StringIO(), force_terminal=True, color_system="truecolor", width=80)
    console.print(text)
    output = console.file.getvalue()  # type: ignore[attr-defined]
    assert f";{DOCS_URL}\x1b\\" in output  # OSC 8 hyperlink to the docs
    assert len(set(TRUECOLOR.findall(output))) > 10


def test_help_frame_and_epilog() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    output = strip_ansi(result.output)
    assert output.startswith("\n ")  # a blank line, then the banner
    assert output.count(DOCS_URL) == 1  # Typer's own epilog is suppressed
    lines = output.splitlines()
    assert lines[-2].strip() == DOCS_URL  # the epilog closes the help ...
    assert lines[-1] == "" and not output.endswith("\n\n\n")  # ... then one blank line


def test_panel_is_restored_after_help(monkeypatch: pytest.MonkeyPatch) -> None:
    render_help(monkeypatch)
    assert typer_rich_utils.Panel is RichPanel


def test_context_manager_restores_on_error() -> None:
    with pytest.raises(RuntimeError), gradient_help_panels(["red", "blue"]):
        assert typer_rich_utils.Panel is not RichPanel
        raise RuntimeError
    assert typer_rich_utils.Panel is RichPanel


def test_make_help_panel_keeps_error_panel_plain() -> None:
    factory = make_help_panel(["red", "blue"])
    panel = factory(Text("x"), title=typer_rich_utils.ERRORS_PANEL_TITLE, border_style="red")
    assert type(panel) is RichPanel
    gradient = factory(Text("x"), title="Options", border_style="dim", title_align="left")
    assert isinstance(gradient, GradientPanel) and gradient.border_only


def test_help_colors_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GRADIENT_COLORS", "red, blue")
    assert help_colors() == ["red", "blue"]
    monkeypatch.setenv("GRADIENT_COLORS", "notacolor")
    assert len(help_colors()) == 5
    monkeypatch.delenv("GRADIENT_COLORS")
    assert len(help_colors()) == 5


def test_version_markup() -> None:
    markup = version_markup("1.2.3")
    assert markup.strip() == "[bold]gradient 1.2.3[/bold]"
    assert markup.startswith(" ")  # indented on the help screen


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_shows_version_banner_first(flag: str) -> None:
    result = runner.invoke(app, [flag])
    assert result.exit_code == 0
    output = strip_ansi(result.output)
    lines = output.splitlines()
    assert lines[0] == ""
    assert lines[1].strip() == f"gradient {VERSION}"
    assert "Usage:" in output


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["-h"], ["--help"]),
        (["README.md", "-h"], ["README.md", "--help"]),
        (["-h", "2", "README.md"], ["-h", "2", "README.md"]),
        (["--", "-h"], ["--", "-h"]),
        ([], []),
    ],
)
def test_expand_bare_help_flag(args: list[str], expected: list[str]) -> None:
    assert expand_bare_help_flag(args) == expected


def test_head_short_flag_still_works(tmp_path) -> None:  # noqa: ANN001
    source = tmp_path / "data.py"
    source.write_text("one = 1\ntwo = 2\nthree = 3\n")
    result = runner.invoke(app, ["-h", "1", str(source), "--syntax"])
    assert result.exit_code == 0
    assert "one" in result.output and "three" not in result.output


@pytest.mark.parametrize("terminal", [False, True])
def test_banner_is_static_gradient(terminal: bool) -> None:
    out = io.StringIO()
    console = Console(file=out, force_terminal=terminal, color_system="truecolor", width=40)
    started = time.monotonic()
    show_version_banner(console, ["red", "blue"])
    assert time.monotonic() - started < 1.0  # never waits on an animation
    output = out.getvalue()
    assert Text.from_ansi(output).plain.strip() == f"gradient {VERSION}"
    if terminal:
        # Several distinct truecolor foregrounds: a gradient, printed once (no Live redraws).
        assert len(set(re.findall(r"\x1b\[[0-9;]*38;2;(\d+;\d+;\d+)", output))) > 3
        assert "\x1b[?25l" not in output and "\x1b[2K" not in output


def test_version_flag_plain_off_terminal() -> None:
    started = time.monotonic()
    result = runner.invoke(app, ["--version"])
    assert time.monotonic() - started < 1.0
    assert result.exit_code == 0
    assert result.output == f"gradient {VERSION}\n"  # no indent, padding or escapes


def test_animated_version_on_terminal() -> None:
    out = io.StringIO()
    console = Console(file=out, force_terminal=True, color_system="truecolor", width=40)
    started = time.monotonic()
    show_animated_version(console, seconds=0.3)
    assert time.monotonic() - started >= 0.3
    output = out.getvalue()
    assert f"gradient {VERSION}" in Text.from_ansi(output).plain
    assert "\x1b[?25l" in output  # drawn with Live (cursor hidden while animating)
    assert len(set(TRUECOLOR.findall(output))) > 3
    assert "38;2;255;255;255" in output  # bold white digits


def test_animated_version_static_when_animation_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    # rich-gradient's config is frozen, so stand in a disabled one for help.py.
    monkeypatch.setattr(help_module, "gradient_config", SimpleNamespace(animation_enabled=False))
    out = io.StringIO()
    console = Console(file=out, force_terminal=True, color_system="truecolor", width=40)
    started = time.monotonic()
    show_animated_version(console, seconds=5.0)
    assert time.monotonic() - started < 1.0
    output = out.getvalue()
    assert "\x1b[?25l" not in output and len(set(TRUECOLOR.findall(output))) > 3
