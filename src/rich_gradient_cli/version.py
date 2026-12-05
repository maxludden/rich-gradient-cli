"""The installed ``rich-gradient-cli`` version, shared by ``--version`` and ``--help``."""

from importlib.metadata import PackageNotFoundError, version

try:
    VERSION = version("rich-gradient-cli")
except PackageNotFoundError:  # pragma: no cover - running from a bare checkout
    VERSION = "0.0.0"

__all__ = ["VERSION"]
