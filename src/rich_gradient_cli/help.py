"""Gradient-colored ``--help`` panels for the ``gradient`` command.

One set of colors (:func:`help_colors`) is picked per help screen and shared by
every part of it:

- the ``gradient <version>`` banner above the usage line (static, not animated);
- each ``rich_help_panel`` group: while help is being formatted,
  :class:`GradientHelpCommand` swaps ``typer.rich_utils.Panel`` for a factory from
  :func:`make_help_panel`, which returns a ``border_only`` ``rich-gradient`` panel;
- any text Typer prints without a color of its own (the description, option help,
  defaults, the usage line): :func:`gradient_plain_text` wraps Typer's console so
  every print goes through :class:`PlainTextGradient`. Text Typer already colors
  (option names, metavars, the gradient panel borders) keeps its color.

The epilog (the docs URL) is drawn separately as a rainbow hyperlink, and the whole
screen is framed by a blank line before and after. A bare trailing ``-h`` also
opens help: ``-h`` is ``--head LINES``, so without a value it would only be a usage
error.
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

import typer.rich_utils as typer_rich_utils
from rich.console import Console, Group, RenderableType
from rich.panel import Panel as RichPanel
from rich.style import Style
from rich.styled import Styled
from rich.text import Text as RichText
from rich_gradient import ColorType, Gradient, Spectrum
from rich_gradient import Panel as GradientPanel
from rich_gradient import Text as GradientText
from rich_gradient import config as gradient_config
from rich_gradient.animated_text import AnimatedText
from typer.core import TyperCommand

from .options import validate_colors
from .version import VERSION

if TYPE_CHECKING:
    # Only for annotations: Typer 0.26+ vendors Click as ``typer._click`` and no
    # longer installs ``click``, so importing it at runtime breaks fresh installs.
    import click

#: Environment variable shared with ``--colors``; also colors the help panels.
COLORS_ENV = "GRADIENT_COLORS"

#: Number of spectrum hues used when ``$GRADIENT_COLORS`` is unset.
DEFAULT_HUES = 5

#: Matches each run of digits in the help banner's version (the dots keep the gradient).
VERSION_PATTERN = r"\d+"

#: Style for the version number in the help banner, drawn over the gradient.
VERSION_DIGITS_STYLE = "bold #ffffff"

#: How long ``gradient --version`` animates on an interactive terminal, in seconds.
VERSION_ANIMATION_SECONDS = 3.0

#: The published documentation, linked from the help epilog.
DOCS_URL = "https://maxludden.github.io/rich-gradient-cli/"


def version_markup(version: str = VERSION) -> str:
    """Return the console markup for the help screen's version banner.

    The leading spaces indent the banner on the help screen; ``--version`` strips them.
    """
    return f"             [bold]gradient {version}[/bold]"


def show_version_banner(console: Console, colors: list[str], *, markup: str | None = None) -> None:
    """Print ``gradient <version>`` to ``console`` in a static gradient of ``colors``.

    The version digits (:data:`VERSION_PATTERN`) are drawn in :data:`VERSION_DIGITS_STYLE` on top of the
    gradient. ``rich_gradient.Text`` takes no highlight rules, so the banner is a
    plain Rich ``Text`` inside a ``Gradient``; ``expand=False`` keeps the color
    ramp spread over the banner instead of the whole line. ``markup`` defaults to
    :func:`version_markup`.
    """
    banner = Gradient(
        RichText.from_markup(version_markup() if markup is None else markup),
        colors=list(colors),
        expand=False,
        highlight_regex={VERSION_PATTERN: VERSION_DIGITS_STYLE},
    )
    console.print(banner)


def show_animated_version(console: Console, *, seconds: float = 6.0) -> None:
    """Print ``gradient <version>`` for ``--version``, animated on an interactive terminal.

    Uses the help screen's colors (:func:`help_colors`) and bold white digits. On a
    terminal (with ``rich-gradient`` animation enabled) the gradient cycles for
    ``seconds`` (default :data:`VERSION_ANIMATION_SECONDS`; Ctrl+C ends it early) and
    its last frame stays on screen. With animation turned off it is one static
    gradient frame. Off a terminal (pipes, files, tests) it is the plain text
    ``gradient <version>``, with no padding, so scripts reading it never wait.
    """
    markup = version_markup().strip()
    if not console.is_terminal:
        console.print(RichText.from_markup(markup).plain, markup=False, highlight=False)
        return
    colors = help_colors()
    if not gradient_config.animation_enabled:
        show_version_banner(console, colors, markup=markup)
        return
    AnimatedText(
        markup,
        colors=colors,
        expand=False,
        highlight_regex={VERSION_PATTERN: VERSION_DIGITS_STYLE},
        console=console,
        duration=VERSION_ANIMATION_SECONDS if seconds is None else seconds,
    ).run()


def epilog_text(url: str) -> GradientText:
    """Return ``url`` as rainbow text that is also a terminal hyperlink to ``url``."""
    return GradientText(url, rainbow=True, style=Style(link=url, underline=False))


def show_epilog(console: Console, epilog: str) -> None:
    """Print the help epilog (a URL) as a right-aligned rainbow hyperlink.

    Click echoes the (empty) formatter output after help, which ends the screen
    with exactly one blank line.
    """
    console.print(epilog_text(epilog.strip()), justify='right')


class PlainTextGradient(Gradient):
    """A gradient that only colors text with no foreground color of its own.

    ``rich_gradient.Gradient`` recolors every cell; this keeps any cell whose style
    already sets a color (Typer's option names and metavars, a gradient panel's
    border) and adds the gradient to the rest. Attributes such as ``dim`` and
    ``bold`` are kept either way.
    """

    def _merge_styles(self, original: Style, gradient_style: Style) -> Style:
        """Keep ``original`` when it has a color, else add the gradient color to it."""
        if original and original.color is not None:
            return original
        return super()._merge_styles(original, gradient_style)


class _PlainTextGradientConsole:
    """Forwards to a Rich console, routing ``print`` through :class:`PlainTextGradient`.

    Typer's help code only calls ``console.print``; every other attribute is passed
    through to the wrapped console unchanged.
    """

    def __init__(self, console: Console, colors: list[str]) -> None:
        self._console = console
        self._colors: list[ColorType] = list(colors)

    def print(self, *objects: RenderableType, style: str | Style | None = None, **kwargs: Any) -> None:
        """Print ``objects`` with ``style``, coloring their uncolored text."""
        renderable: RenderableType = Group(*objects)
        if style:
            renderable = Styled(renderable, style)
        self._console.print(PlainTextGradient(renderable, colors=self._colors), **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._console, name)


def help_colors() -> list[str]:
    """Return the help-panel colors: ``$GRADIENT_COLORS``, else a random spectrum.

    An invalid ``$GRADIENT_COLORS`` falls back to the spectrum rather than
    failing ``--help``.
    """
    try:
        colors = validate_colors(os.environ.get(COLORS_ENV) or None)
    except ValueError:
        colors = None
    return colors or Spectrum(DEFAULT_HUES).hex


def make_help_panel(colors: list[str]) -> Callable[..., RenderableType]:
    """Return a stand-in for ``rich.panel.Panel`` that draws help panels in ``colors``.

    The returned factory accepts the keyword arguments Typer passes to
    ``rich.panel.Panel``. It builds a ``border_only`` gradient panel, so only the
    border and title are colored; the error panel (shown for usage errors) stays a
    plain Rich panel.
    """

    def help_panel(renderable: RenderableType, **kwargs: Any) -> RenderableType:
        if kwargs.get("title") == typer_rich_utils.ERRORS_PANEL_TITLE:
            return RichPanel(renderable, **kwargs)
        # Typer's border style is "dim", which would mute the gradient.
        kwargs.pop("border_style", None)
        return GradientPanel(renderable, colors=list(colors), border_only=True, **kwargs)

    return help_panel


@contextmanager
def gradient_plain_text(colors: list[str]) -> Iterator[None]:
    """Temporarily make Typer's help console give uncolored text a gradient of ``colors``.

    Only the stdout console is wrapped; the stderr console Typer uses for errors is
    left alone.
    """
    original = typer_rich_utils._get_rich_console

    def get_console(stderr: bool = False) -> Console:
        console = original(stderr=stderr)
        if stderr:
            return console
        return _PlainTextGradientConsole(console, colors)  # type: ignore[return-value]

    typer_rich_utils._get_rich_console = get_console
    try:
        yield
    finally:
        typer_rich_utils._get_rich_console = original


@contextmanager
def gradient_help_panels(colors: list[str] | None = None) -> Iterator[None]:
    """Temporarily make Typer draw its help panels with a gradient border and title.

    Every panel in one help screen shares the same ``colors`` (default:
    :func:`help_colors`), so the panels match each other.
    """
    original = typer_rich_utils.Panel
    typer_rich_utils.Panel = make_help_panel(colors or help_colors())  # type: ignore[assignment,misc]
    try:
        yield
    finally:
        typer_rich_utils.Panel = original  # type: ignore[misc]


def expand_bare_help_flag(args: list[str]) -> list[str]:
    """Turn a trailing ``-h`` with no value into ``--help``.

    ``-h`` is short for ``--head LINES``, so ``gradient -h`` (or ``gradient FILE -h``)
    would otherwise fail with "requires an argument". ``-h N`` keeps meaning
    ``--head N``, and a ``-h`` after ``--`` is literal text.
    """
    if args and args[-1] == "-h" and "--" not in args[:-1]:
        return [*args[:-1], "--help"]
    return args


class GradientHelpCommand(TyperCommand):
    """A Typer command whose help is drawn in one gradient, framed by blank lines."""

    def parse_args(self, ctx: "click.Context", args: list[str]) -> list[str]:
        """Parse ``args``, treating a bare trailing ``-h`` as ``--help``."""
        return super().parse_args(ctx, expand_bare_help_flag(args))

    def format_help(self, ctx: "click.Context", formatter: "click.HelpFormatter") -> None:
        """Print a gradient help screen: banner, Typer's help, then a rainbow epilog link.

        A blank line comes first; the blank line at the end is the newline Click
        echoes after help (see :func:`show_epilog`). The epilog is cleared while
        Typer formats its part, so only the hyperlinked version printed here appears.
        """
        console = typer_rich_utils._get_rich_console()
        colors = help_colors()
        console.print()
        show_version_banner(console, colors)
        epilog, self.epilog = self.epilog, None
        try:
            with gradient_help_panels(colors), gradient_plain_text(colors):
                super().format_help(ctx, formatter)
        finally:
            self.epilog = epilog
        if epilog:
            show_epilog(console, epilog)
