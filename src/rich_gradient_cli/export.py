"""Export renderables to SVG or HTML files."""

from __future__ import annotations

import io
from pathlib import Path

from rich.console import Console, RenderableType
from rich.padding import Padding, PaddingDimensions
from rich_gradient.theme import GRADIENT_TERMINAL_THEME


def _recorder(renderable: RenderableType, width: int | None) -> Console:
    """Print ``renderable`` to a truecolor recording console and return it."""
    recorder = Console(
        record=True,
        force_terminal=True,
        color_system="truecolor",
        width=width,
        file=io.StringIO(),
    )
    recorder.print(renderable)
    return recorder


def export_renderable(
    renderable: RenderableType,
    *,
    svg: str | None = None,
    html: str | None = None,
    width: int | None = None,
    svg_padding: PaddingDimensions | None = None,
) -> None:
    """Render ``renderable`` to a recording console and save SVG and/or HTML.

    Args:
        renderable: What to render.
        svg: Destination SVG path, if any.
        html: Destination HTML path, if any.
        width: Console width in cells; defaults to Rich's detected width.
        svg_padding: Extra padding around the SVG image only, so it doesn't
            sit flush against the window frame.

    Raises:
        OSError: If a destination cannot be written.
    """
    if svg:
        framed = Padding(renderable, svg_padding) if svg_padding is not None else renderable
        Path(svg).write_text(
            _recorder(framed, width).export_svg(
                title="rich-gradient", theme=GRADIENT_TERMINAL_THEME, clear=False
            ),
            encoding="utf-8",
        )
    if html:
        Path(html).write_text(
            _recorder(renderable, width).export_html(theme=GRADIENT_TERMINAL_THEME),
            encoding="utf-8",
        )


__all__ = ["export_renderable"]
