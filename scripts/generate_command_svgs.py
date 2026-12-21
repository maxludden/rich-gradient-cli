"""Generate terminal-screenshot SVGs, and the matching command snippets, for the docs.

The look matches the SVGs on https://maxludden.github.io/rich-gradient: the
``GRADIENT_TERMINAL_THEME`` (black background), a narrow window titled
``rich-gradient-cli``, and ``1,2`` padding around the output. Each example is run
as a subprocess with forced colour output; the ANSI result is replayed into a
recording Rich console and exported.

Every SVG is named after the mode or option it shows, and gets a shell snippet
with the exact command(s) that produced it. The docs include the snippet in a
code block right above the image (``--8<-- "docs/snippets/<group>/<name>.sh"``),
so the sample code and the screenshot can't drift apart.

Outputs (``uv run python scripts/generate_command_svgs.py``):

* ``docs/img/commands/<name>.svg`` + ``docs/snippets/commands/<name>.sh`` - ``help``
  plus one per renderable mode.
* ``docs/img/options/<name>.svg`` + ``docs/snippets/options/<name>.sh`` - one per
  gradient/layout/content/output option.
* ``docs/snippets/commands/help.txt`` - ``gradient --help`` as plain text. The docs
  include it (``docs/options.md``), and :func:`write_help_text` copies it into
  ``README.md`` between the ``<!-- gradient-help:start -->`` /
  ``<!-- gradient-help:end -->`` markers, since GitHub can't include files.

``--animate`` and ``--pager`` need an interactive terminal and have no SVG.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from rich.console import Console
from rich.padding import Padding
from rich.text import Text
from rich_gradient.theme import GRADIENT_TERMINAL_THEME

ROOT = Path(__file__).resolve().parent.parent
IMG_OUT = ROOT / "docs" / "img"
SNIPPETS_OUT = ROOT / "docs" / "snippets"
WIDTH = 72  # columns the CLI renders into
HELP_WIDTH = 100  # --help tables need more room than the examples
HELP_TEXT = SNIPPETS_OUT / "commands" / "help.txt"  # plain-text --help for the docs
README = ROOT / "README.md"
HELP_START = "<!-- gradient-help:start -->"  # README markers around the --help block
HELP_END = "<!-- gradient-help:end -->"
TITLE = "rich-gradient-cli"  # window title of every screenshot
PADDING = (1, 2)  # (vertical, horizontal) padding around the output inside the window

CSV = "name,language,stars\nrich,python,50000\ntyper,python,15000\nuv,rust,40000\n"
SEMI_CSV = "name;language;stars\nrich;python;50000\ntyper;python;15000\n"
PY = "def greet(name):\n    if name:\n        for _ in range(2):\n            print(f'hi {name}')\n"
LOREM = "Gradients make terminal output easier to scan and a lot more fun to read."

#: One command: ``(argv after "gradient", optional stdin)``.
Command = tuple[list[str], str | None]
#: An example is one or more commands stacked in a single screenshot.
Example = list[Command]


def one(argv: list[str], stdin: str | None = None) -> Example:
    """Build an example that runs a single command."""
    return [(argv, stdin)]


def many(*argvs: list[str]) -> Example:
    """Build an example that stacks several commands in one screenshot."""
    return [(argv, None) for argv in argvs]


# Renderable modes -> docs/img/commands/<name>.svg
MODES: dict[str, Example] = {
    "text": one(["--colors", "red,#ff9900,#ffff00,lime,cyan", "-s", "bold", "Hello gradient"]),
    "highlight": one(
        ["--colors", "magenta,cyan", "--highlight-word", "error=bold white on red",
         "-s", "bold", "Highlight error text"],
    ),
    "markdown": one(["-", "--markdown", "--colors", "magenta,cyan"],
                    "# Hello\n\nSome **bold** and *italic* text.\n\n- one\n- two\n"),
    "panel": one(["--panel", "rounded", "--title", "Error", "--colors", "red,#ff7090",
                  "-s", "bold", "This is an error message."]),
    "rule": one(["--rule", "Blue to Green to Cyan", "--colors", "blue,#00ff00,cyan"]),
    "spectrum": one(["--spectrum", "--hues", "7"]),
    "syntax": one(["pyproject.toml", "--lexer", "toml", "--line-numbers", "--head", "8",
                   "--colors", "yellow,magenta"]),
    "json": one(["-", "--json", "--colors", "cyan,magenta"],
                '{"name": "gradient", "tags": ["cli", "rich"], "stars": 5}'),
    "csv": one(["-", "--csv", "--colors", "cyan,magenta"], CSV),
    "tree": one(["--tree", "src", "--colors", "lime,cyan"]),
    "columns": one(["-", "--columns", "--colors", "red,blue"],
                   "alpha\nbeta\ngamma\ndelta\nepsilon\n"),
    "rst": one(["-", "--rst", "--colors", "orange,magenta"],
               "Title\n=====\n\nSome *emphasis* and a list:\n\n- one\n- two\n"),
    "inspect": one(["str", "--inspect", "--colors", "green,cyan"]),
    "usage": one(["-", "--usage", "--colors", "cyan,magenta"],
                 "Usage: mytool [OPTIONS] <FILE>\n\nRender a file.\n\nOptions:\n"
                 "  -o, --output <PATH>  Write the result to PATH\n"
                 "  -q, --quiet          Print nothing but errors\n"
                 "  -h, --help           Show this message and exit\n"),
    "ipynb": one(["-", "--ipynb", "--colors", "cyan,magenta"],
                 '{"cells":[{"cell_type":"code","execution_count":1,"source":["print(1 + 1)"],'
                 '"outputs":[{"output_type":"stream","text":["2\\n"]}]}],'
                 '"metadata":{"kernelspec":{"language":"python"}}}'),
    "print": one(["-p", "[bold]Bold[/bold], [italic]italic[/italic] and [u]underlined[/u]",
                  "--colors", "red,gold,lime"]),
}

# Options -> docs/img/options/<name>.svg
OPTIONS: dict[str, Example] = {
    # --- Gradient ---------------------------------------------------------------
    "colors": one(["--colors", "red,#ff9900,#ffff00,lime,cyan,magenta", "-s", "bold",
                   "Any Rich, CSS or hex colors"]),
    "bgcolors": one(["--colors", "white", "--bgcolors", "navy,purple", "-s", "bold",
                     "Background gradient"]),
    "rainbow": one(["--rainbow", "-s", "bold", "Rainbow gradient text"]),
    "hues": many(["--hues", "3", "-s", "bold", "Three hues"],
                 ["--hues", "9", "-s", "bold", "Nine hues, a smoother sweep"]),
    "repeat-scale": many(["--repeat-scale", "1", "--rule", "repeat 1", "--colors", "red,cyan"],
                         ["--repeat-scale", "3", "--rule", "repeat 3", "--colors", "red,cyan"]),
    "highlight-word": one(["--colors", "magenta,cyan", "-s", "bold",
                           "--highlight-word", "error=bold white on red",
                           "--highlight-word", "ok=bold black on lime",
                           "ok ok error ok"]),
    "highlight-regex": one(["--colors", "magenta,cyan", "-s", "bold",
                            "--highlight-regex", r"\d+=bold black on yellow",
                            "Build 42 passed in 7 seconds"]),
    # --- Layout -----------------------------------------------------------------
    "align": many(["--left", "-w", "60", "--colors", "red,gold", "-s", "bold", "left"],
                  ["--center", "-w", "60", "--colors", "red,gold", "-s", "bold", "center"],
                  ["--right", "-w", "60", "--colors", "red,gold", "-s", "bold", "right"]),
    "text-align": many(
        ["-L", "-w", "44", "--colors", "cyan,magenta", LOREM],
        ["-C", "-w", "44", "--colors", "cyan,magenta", LOREM],
        ["-R", "-w", "44", "--colors", "cyan,magenta", LOREM],
        ["-F", "-w", "44", "--colors", "cyan,magenta", LOREM],
    ),
    "width": many(["-w", "30", "--colors", "lime,cyan", LOREM],
                  ["-W", "40", "--colors", "lime,cyan", "short"]),
    "expand": many(["--expand", "--colors", "red,blue", "-s", "bold", "expanded"],
                   ["--no-expand", "--panel", "square", "--colors", "red,blue", "shrunk"]),
    "padding": one(["--panel", "rounded", "-d", "1,6", "--colors", "yellow,magenta",
                    "-s", "bold", "1 line, 6 columns of padding"]),
    "panel-boxes": many(
        *(["--panel", box, "--colors", "cyan,magenta", "--no-expand", "-s", "bold", box]
          for box in ("ascii", "square", "rounded", "heavy", "double")),
    ),
    "panel-style": one(["--panel", "heavy", "--panel-style", "bold white", "--colors", "red,gold",
                        "-s", "bold", "A white panel border"]),
    "title-caption": one(["--panel", "rounded", "--title", "Build", "--caption", "42 passed",
                          "--colors", "lime,cyan", "-s", "bold", "All checks passed."]),
    # --- Content ----------------------------------------------------------------
    "style": one(["--colors", "orange,magenta", "-s", "bold italic underline", "Styled text"]),
    "no-markup": many(["--colors", "cyan,magenta", "[bold]markup[/bold] is parsed"],
                      ["--no-markup", "--colors", "cyan,magenta", "[bold]markup[/bold] is literal"]),
    "emoji": one(["-j", "--colors", "yellow,magenta", "-s", "bold", "Ship it :rocket: :sparkles:"]),
    "head-tail": many(["pyproject.toml", "--syntax", "--head", "4", "--colors", "yellow,magenta"],
                      ["pyproject.toml", "--syntax", "--tail", "4", "--colors", "yellow,magenta"]),
    "lexer-theme": one(["-", "--syntax", "--lexer", "python", "--theme", "dracula",
                        "--colors", "cyan,magenta"], PY),
    "line-numbers": one(["-", "--syntax", "--lexer", "python", "-n", "--colors", "lime,cyan"], PY),
    "guides": one(["-", "--syntax", "--lexer", "python", "-g", "--colors", "orange,magenta"], PY),
    "rule-style": many(["--rule", "thickness 0", "--thickness", "0", "--colors", "cyan,magenta"],
                       ["--rule", "thickness 1", "--thickness", "1", "--colors", "cyan,magenta"],
                       ["--rule", "thickness 2", "--thickness", "2", "--colors", "cyan,magenta"],
                       ["--rule", "thickness 3", "--thickness", "3", "--colors", "cyan,magenta"],
                       ["--rule", "custom char", "--rule-char", "*", "--colors", "cyan,magenta"]),
    "delimiter": one(["-", "--csv", "--delimiter", ";", "--colors", "cyan,magenta"], SEMI_CSV),
    "no-header": one(["-", "--csv", "--no-header", "--colors", "cyan,magenta"], CSV),
    "max-depth": many(["--tree", "src", "--max-depth", "1", "--colors", "lime,cyan"],
                      ["--tree", "src", "--max-depth", "3", "--colors", "lime,cyan"]),
    "spectrum-output": many(["--spectrum", "--spectrum-output", "names", "--hues", "5"],
                            ["--spectrum", "--spectrum-output", "hex", "--hues", "5"]),
}


#: Named colors are drawn from the terminal theme's muted ANSI palette; the site's
#: screenshots use vivid hex values, so ``--colors``/``--bgcolors`` names are swapped
#: for these when generating (the doc snippets keep the readable names).
VIVID = {
    "red": "#ff3b3b", "orange": "#ff9500", "yellow": "#ffd700", "gold": "#ffd700",
    "lime": "#7dff00", "green": "#22c55e", "cyan": "#22d3ee", "blue": "#3b82f6",
    "magenta": "#d946ef", "white": "#ffffff", "navy": "#1e3a8a", "purple": "#a855f7",
}


def vivid(argv: list[str]) -> list[str]:
    """Replace named colors that follow ``--colors``/``--bgcolors`` with vivid hex values."""
    out = list(argv)
    for i, arg in enumerate(out[:-1]):
        if arg in {"--colors", "--bgcolors"}:
            out[i + 1] = ",".join(VIVID.get(c.strip(), c.strip()) for c in out[i + 1].split(","))
    return out


def _env() -> dict[str, str]:
    """Environment for subprocesses: forced truecolor, fixed width, no user config."""
    env = {**os.environ, "FORCE_COLOR": "1", "COLUMNS": str(WIDTH), "COLORTERM": "truecolor"}
    for name in ("NO_COLOR", "AMPLITUDE_API_KEY", "GRADIENT_COLORS", "RICH_THEME"):
        env.pop(name, None)
    return env


def run(argv: list[str], stdin: str | None, *, columns: int = WIDTH) -> str:
    """Run ``gradient`` with ``argv`` and return its ANSI-coloured stdout."""
    env = _env()
    env["COLUMNS"] = str(columns)
    with tempfile.TemporaryDirectory() as config_home:
        env["XDG_CONFIG_HOME"] = config_home  # never read the user's real telemetry config
        result = _run_cli(vivid(argv), stdin, env)
    if result.returncode != 0:
        raise RuntimeError(f"{argv} failed ({result.returncode}): {result.stderr}")
    return result.stdout.rstrip("\n")


def _cli_command() -> list[str]:
    """Return the command that runs the CLI as ``gradient``.

    Prefer the ``gradient`` script installed beside this interpreter, so help says
    ``Usage: gradient ...``; ``python -m rich_gradient_cli`` (the fallback) would
    show up in the usage line instead.
    """
    script = Path(sys.executable).with_name("gradient")
    return [str(script)] if script.is_file() else [sys.executable, "-m", "rich_gradient_cli"]


def _run_cli(argv: list[str], stdin: str | None, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Run the CLI; ``argv`` comes only from the static example tables."""
    return subprocess.run(  # nosec B603 # nosemgrep
        [*_cli_command(), *argv],
        input=stdin, capture_output=True, text=True, cwd=ROOT, env=env, check=False,
    )


def plain_help(*, columns: int = HELP_WIDTH) -> str:
    """Return ``gradient --help`` as plain text: no color, no hyperlinks, no trailing spaces.

    Color is forced off by removing everything that makes Rich or Typer force a
    terminal (``FORCE_COLOR``, ``PY_COLORS``, ``GITHUB_ACTIONS``) and setting
    ``NO_COLOR``; stdout is a pipe, so the output is plain characters.
    """
    env = {**os.environ, "COLUMNS": str(columns), "NO_COLOR": "1", "TERM": "dumb"}
    for name in ("FORCE_COLOR", "PY_COLORS", "GITHUB_ACTIONS", "COLORTERM",
                 "AMPLITUDE_API_KEY", "GRADIENT_COLORS", "RICH_THEME"):
        env.pop(name, None)
    with tempfile.TemporaryDirectory() as config_home:
        env["XDG_CONFIG_HOME"] = config_home  # never read the user's real telemetry config
        result = _run_cli(["--help"], None, env)
    if result.returncode != 0:
        raise RuntimeError(f"--help failed ({result.returncode}): {result.stderr}")
    lines = [line.rstrip() for line in result.stdout.splitlines()]
    return "\n".join(lines).strip("\n") + "\n"


def replace_between_markers(text: str, block: str, *, start: str = HELP_START, end: str = HELP_END) -> str:
    """Return ``text`` with everything between the ``start`` and ``end`` lines set to ``block``.

    Raises:
        ValueError: If either marker is missing, or ``end`` comes before ``start``.
    """
    head, sep, rest = text.partition(start)
    if not sep:
        raise ValueError(f"marker {start!r} not found")
    _, sep, tail = rest.partition(end)
    if not sep:
        raise ValueError(f"marker {end!r} not found after {start!r}")
    return f"{head}{start}\n{block.rstrip(chr(10))}\n{end}{tail}"


def help_markdown(help_text: str) -> str:
    """Return ``help_text`` as a collapsible ``gradient --help`` code block for the README."""
    return (
        "<details>\n<summary><code>gradient --help</code></summary>\n\n"
        f"```text\n{help_text.rstrip(chr(10))}\n```\n\n</details>"
    )


def write_help_text() -> None:
    """Save plain-text ``--help`` to ``HELP_TEXT`` and refresh the copy in ``README.md``.

    ``docs/options.md`` includes ``HELP_TEXT`` with ``--8<--``, so the docs need no
    edit; the README gets the text pasted between its ``gradient-help`` markers.
    """
    help_text = plain_help()
    HELP_TEXT.write_text(help_text, encoding="utf-8")
    readme = README.read_text(encoding="utf-8")
    README.write_text(replace_between_markers(readme, help_markdown(help_text)), encoding="utf-8")
    print(f"wrote {HELP_TEXT.relative_to(ROOT)} + README.md --help block")


def shell_command(argv: list[str], stdin: str | None) -> str:
    """Render one command as the shell line a reader would type (readable color names).

    Commands that read stdin are shown as a quoted heredoc piped into ``gradient``.
    """
    line = shlex.join(["gradient", *argv])
    if stdin is None:
        return line
    return f"cat <<'EOF' | {line}\n{stdin.rstrip(chr(10))}\nEOF"


def export(ansi: str, path: Path, *, width: int = WIDTH) -> None:
    """Write ``ansi`` to ``path`` as an SVG titled ``rich-gradient-cli``, padded by ``PADDING``."""
    pad_y, pad_x = PADDING
    console = Console(record=True, width=width + 2 * pad_x, file=open(os.devnull, "w"),
                      force_terminal=True)
    console.print(Padding(Text.from_ansi(ansi), PADDING), soft_wrap=True)
    console.save_svg(str(path), title=TITLE, theme=GRADIENT_TERMINAL_THEME)


def write_example(group: str, name: str, commands: list[Command], *, width: int = WIDTH) -> None:
    """Run ``commands`` and write ``img/<group>/<name>.svg`` and ``snippets/<group>/<name>.sh``."""
    blocks = [run(argv, stdin, columns=width) for argv, stdin in commands]
    export("\n\n".join(blocks), IMG_OUT / group / f"{name}.svg", width=width)
    snippet = "\n".join(shell_command(argv, stdin) for argv, stdin in commands)
    (SNIPPETS_OUT / group / f"{name}.sh").write_text(snippet + "\n", encoding="utf-8")
    print(f"wrote {group}/{name}.svg + .sh")


def main() -> None:
    """Generate every SVG and snippet, and the plain-text ``--help`` (docs + README)."""
    for group in ("commands", "options"):
        (IMG_OUT / group).mkdir(parents=True, exist_ok=True)
        (SNIPPETS_OUT / group).mkdir(parents=True, exist_ok=True)
    write_example("commands", "help", [(["--help"], None)], width=HELP_WIDTH)
    write_help_text()
    for name, commands in MODES.items():
        write_example("commands", name, commands)
    for name, commands in OPTIONS.items():
        write_example("options", name, commands)


if __name__ == "__main__":
    main()
