"""Public dump-and-die API — terminal only."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from pydump.core import caller_frame, set_project_root
from pydump.helpers import install_helpers as _install_helpers
from pydump.text import format_dump

__all__ = ['dd', 'dump', 'configure', 'render_text', 'install_helpers']


def configure(*, project_root: Path | str | None = None) -> None:
    """Set project root for relative // file:line tips."""
    set_project_root(project_root)


def render_text(
    *args: Any,
    color: bool | None = None,
    source: str | None = None,
    skip_packages: tuple[str, ...] = (),
    **kwargs: Any,
) -> str:
    """Build dump text without printing or exiting."""
    labels = [None] * len(args) + [str(k) for k in kwargs]
    values = list(args) + list(kwargs.values())
    if source is None:
        source = caller_frame(skip_packages=skip_packages)
    return format_dump(*values, labels=labels, color=color, source=source, skip_packages=skip_packages)


def dump(*args: Any, **kwargs: Any) -> None:
    """Print dump to stderr, keep running."""
    print(render_text(*args, **kwargs), file=sys.stderr)


def dd(*args: Any, **kwargs: Any) -> None:
    """Show the dump and stop the current pytest session or CLI process."""
    text = render_text(*args, **kwargs)
    # A child process may inherit PYTEST_CURRENT_TEST without running pytest.
    pytest = sys.modules.get('pytest')
    if pytest is not None and 'PYTEST_CURRENT_TEST' in os.environ:
        # The exit reason is visible even when pytest captures both streams.
        pytest.exit(f'dd()\n{text}\n', returncode=1)
    print(text, file=sys.stderr)
    raise SystemExit(1)


def install_helpers() -> None:
    """Expose ``dd`` / ``dump`` as builtins (Laravel-style)."""
    _install_helpers(dd=dd, dump=dump)
