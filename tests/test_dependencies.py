"""Tests that every third-party module the package imports is a declared dependency.

A module that is only installed because another dependency happens to pull it in
works in the locked dev environment but breaks a fresh install as soon as that
dependency drops it. That is how 0.4.10 and 0.4.11 shipped a ``help.py`` that
imported ``click`` after Typer 0.26 stopped depending on it, which broke the
Homebrew formula's ``gradient --version`` test.
"""

import ast
import re
import sys
import tomllib
from collections.abc import Iterator
from importlib.metadata import packages_distributions
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "src" / "rich_gradient_cli"
PACKAGE_NAME = "rich_gradient_cli"


def normalize(name: str) -> str:
    """Return a distribution name in PEP 503 normalized form.

    Args:
        name: A distribution name such as ``"Rich_Gradient"``.

    Returns:
        The lower-cased name with runs of ``-``, ``_`` and ``.`` replaced by ``-``.
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def declared_dependencies() -> set[str]:
    """Return the normalized names of the runtime dependencies in ``pyproject.toml``.

    Returns:
        The distribution names listed in ``[project].dependencies``, normalized.
    """
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return {normalize(re.split(r"[\s<>=!~;\[(]", requirement, maxsplit=1)[0]) for requirement in project["dependencies"]}


def is_type_checking_block(node: ast.AST) -> bool:
    """Return whether ``node`` is an ``if TYPE_CHECKING:`` (or ``typing.TYPE_CHECKING``) block.

    Args:
        node: Any AST node.

    Returns:
        ``True`` for an ``if`` statement whose test is ``TYPE_CHECKING``.
    """
    if not isinstance(node, ast.If):
        return False
    test = node.test
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def runtime_imports(tree: ast.AST) -> Iterator[str]:
    """Yield the top-level module name of every absolute import that runs at runtime.

    Imports inside ``if TYPE_CHECKING:`` blocks are skipped, because they only
    exist for type checkers. Imports inside functions are included.

    Args:
        tree: A parsed module.

    Yields:
        The first dotted component of each imported module, e.g. ``"rich"`` for
        ``from rich.console import Console``.
    """
    for node in ast.iter_child_nodes(tree):
        if is_type_checking_block(node):
            # The else branch of ``if TYPE_CHECKING:`` does run.
            for child in getattr(node, "orelse", []):
                yield from runtime_imports(ast.Module(body=[child], type_ignores=[]))
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".")[0]
        yield from runtime_imports(node)


def test_runtime_imports_are_declared_dependencies() -> None:
    """Every third-party import in the package comes from a declared dependency."""
    declared = declared_dependencies()
    distributions = packages_distributions()
    undeclared: list[str] = []
    for path in sorted(PACKAGE_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for module in sorted(set(runtime_imports(tree))):
            if module == PACKAGE_NAME or module in sys.stdlib_module_names:
                continue
            providers = {normalize(dist) for dist in distributions.get(module, [])}
            if not providers & declared:
                undeclared.append(f"{path.relative_to(ROOT)}: {module} (from {sorted(providers) or 'nothing installed'})")
    assert not undeclared, "Imported but not in [project].dependencies:\n" + "\n".join(undeclared)


def test_type_checking_imports_are_skipped() -> None:
    """Imports under ``if TYPE_CHECKING:`` don't count, but its ``else`` branch does."""
    tree = ast.parse(
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n"
        "    import click\n"
        "else:\n"
        "    import rich\n"
        "def f():\n"
        "    import typer\n"
    )
    assert set(runtime_imports(tree)) == {"typing", "rich", "typer"}
