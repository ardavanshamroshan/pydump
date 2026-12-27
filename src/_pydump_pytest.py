"""Optional pytest hooks. Loading the plugin must not install pydump builtins."""

import os
import sys
from contextvars import ContextVar

import pytest


class DumpExit(pytest.exit.Exception):
    """Distinguish a dump from an unrelated pytest.exit()."""


terminal_color: ContextVar[bool | None] = ContextVar('pydump_color', default=None)
_dump = pytest.StashKey[tuple[str, str | None]]()


def _clear_dump_traceback(exc: DumpExit) -> None:
    # pytest stores exceptions from test bodies for post-mortem debugging.
    # Drop only references belonging to this dump, never another exception.
    if getattr(sys, 'last_exc', None) is exc:
        del sys.last_exc
    if getattr(sys, 'last_value', None) is exc:
        del sys.last_value
        if getattr(sys, 'last_type', None) is type(exc):
            del sys.last_type
    tb = exc.__traceback__
    while tb is not None:
        if tb is getattr(sys, 'last_traceback', None):
            del sys.last_traceback
            break
        tb = tb.tb_next


@pytest.hookimpl(wrapper=True)
def pytest_runtestloop(session):
    reporter = session.config.pluginmanager.getplugin('terminalreporter')
    previous_test = os.environ.get('PYTEST_CURRENT_TEST')
    token = terminal_color.set(bool(reporter and reporter.hasmarkup))
    try:
        return (yield)
    except DumpExit as exc:
        _clear_dump_traceback(exc)
        # Keep pytest's cleanup and nonzero exit, without its interrupt banner.
        session.config.stash[_dump] = (exc.msg, previous_test)
        # The optional summary counter must never prevent the dump itself.
        add_stats = getattr(reporter, '_add_stats', None)
        if add_stats is not None:
            add_stats('dump', ['dd()'])
        raise session.Failed() from None
    finally:
        terminal_color.reset(token)


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_sessionfinish(session):
    if _dump not in session.config.stash:
        return (yield)

    # Interrupted tests still have fixture finalizers. Keep them in pytest mode
    # until cleanup finishes, even if a finalizer itself calls dd().
    text, previous_test = session.config.stash[_dump]
    del session.config.stash[_dump]
    reporter = session.config.pluginmanager.getplugin('terminalreporter')
    token = terminal_color.set(bool(reporter and reporter.hasmarkup))
    try:
        result = yield
    except DumpExit as cleanup:
        text += f'\n\n{cleanup.msg}'
        result = None
    finally:
        terminal_color.reset(token)
        # Early exit bypasses pytest's normal end-of-item cleanup.
        if previous_test is None:
            os.environ.pop('PYTEST_CURRENT_TEST', None)
        else:
            os.environ['PYTEST_CURRENT_TEST'] = previous_test
        if reporter:
            reporter.write_line(f'\n{text}\n')
        else:
            print(text, file=sys.stderr)
    return result
