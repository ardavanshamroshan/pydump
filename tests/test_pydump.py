"""Smoke tests for pydump."""

import subprocess
import sys

import pytest

from pydump import configure, dd, dump, render_text


def test_render_text_dict():
    text = render_text({'tags': ['python', 'debug']}, color=False)
    assert 'dict:1' in text
    assert 'list:2' in text
    assert '=>' in text
    assert '▶' not in text
    assert '▼' not in text
    assert 'python' in text
    assert 'debug' in text


def test_render_text_fully_expanded():
    text = render_text({
        'id': 1,
        'tags': ['a', 'b', 'c'],
    }, color=False)
    assert '"tags" => list:3 [' in text
    assert '0 => "a"' in text or '0 =>' in text and '"a"' in text
    assert '[▶]' not in text


def test_render_text_scalar_tip():
    configure(project_root='.')
    text = render_text('Post not found', color=False)
    assert 'Post not found' in text
    assert '//' in text


def test_dump_stderr(capsys):
    dump('hello')
    err = capsys.readouterr().err
    assert 'hello' in err


def test_cli_dd_exits(monkeypatch, capsys):
    monkeypatch.delenv('PYTEST_CURRENT_TEST')
    with pytest.raises(SystemExit) as ei:
        dd({'a': 1})
    assert ei.value.code == 1
    assert 'dict:1' in capsys.readouterr().err


def test_cli_child_inherits_test_environment():
    result = subprocess.run(
        [sys.executable, '-c', "from pydump import dd; dd('child')"],
        capture_output=True, text=True, check=False, timeout=15,
    )
    assert result.returncode == 1
    assert 'child' in result.stderr
    assert 'Traceback' not in result.stderr


@pytest.mark.parametrize('phase', ['setup', 'call', 'teardown'])
def test_dd_stops_pytest_with_default_capture(tmp_path, phase):
    test = tmp_path / 'test_example.py'
    test.write_text(f"""
import pytest
from pydump import dd

def probe(phase):
    if phase == {phase!r}:
        value = {{'items': ['visible']}}
        dd(value, count=2)

@pytest.fixture
def sample(request):
    request.addfinalizer(lambda: open('cleaned_up', 'w').close())
    probe('setup')
    yield
    probe('teardown')

def test_first(sample):
    probe('call')

def test_later(sample):
    open('ran_later', 'w').close()
""")
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', test.name], cwd=tmp_path,
        capture_output=True, text=True, check=False, timeout=30,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert not (tmp_path / 'ran_later').exists()
    assert (tmp_path / 'cleaned_up').exists()
    assert output.count('visible') == 1, output
    assert output.count('test_example.py:8') == 1
    assert '_pytest.outcomes.Exit' not in output
    assert 'no tests ran' not in output
    assert 'value = dict:' in output and 'count = 2' in output
    assert '$value' not in output and '$count' not in output
    assert 'SystemExit' not in output and 'AssertionError' not in output


def test_builtins_helpers():
    import builtins

    assert builtins.dd is dd
    assert builtins.dump is dump
    dump('via-builtin')
    with pytest.raises(pytest.exit.Exception) as exc:
        builtins.dd('via-builtin')
    assert exc.value.returncode == 1


def test_tip_on_header_not_after_close():
    text = render_text({'a': 1, 'b': 2}, color=False, source='demo.py:1')
    first, _, rest = text.partition('\n')
    assert first.startswith('dict:2 [')
    assert '// demo.py:1' in first
    assert rest.rstrip().endswith(']')
    assert '// demo.py:1' not in rest


def test_inspect_function_has_details():
    from pydump import inspect_value

    def greet(name: str) -> str:
        return name

    node = inspect_value(greet)
    assert node.kind == 'object'
    assert node.label == 'function'
    keys = {k for k, _ in node.children}
    assert 'attr:name' in keys
    assert 'attr:signature' in keys


def test_inspect_class_has_details():
    from pydump import inspect_value

    class Widget:
        kind = 'demo'

    node = inspect_value(Widget)
    assert node.kind == 'object'
    assert node.label == 'Widget (class)'
    assert node.children


def test_call_arg_names_from_source():
    from pydump.core import _call_arg_names

    assert _call_arg_names('dd(connection)') == ['connection']
    assert _call_arg_names('    dd(connection)') == ['connection']
    assert _call_arg_names('dd(a, b)') == ['a', 'b']
    assert _call_arg_names('dd(foo.bar)') == ['foo.bar']


def test_text_preserves_dollars_in_values_only():
    price = '$10'
    text = render_text(price, color=False)
    assert 'price · scalar · str' in text
    assert '"$10"' in text and '$price' not in text


def test_describe_value():
    from pydump import describe_value, value_kind

    class Widget:
        pass

    assert value_kind(Widget) == 'class'
    assert value_kind(Widget()) == 'object'
    assert describe_value(Widget(), name='connection') == (
        'connection · object · test_describe_value.<locals>.Widget'
    )


def test_inspect_value_respects_max_depth():
    from pydump import inspect_value

    value = {'l1': {'l2': {'l3': {'l4': 'deep'}}}}

    def has_truncated(node) -> bool:
        if node.kind == 'truncated':
            return True
        return any(has_truncated(child) for _, child in node.children)

    shallow = inspect_value(value, max_depth=2)
    assert has_truncated(shallow)

    deep = inspect_value(value, max_depth=10)
    assert not has_truncated(deep)


def test_nested_modules_are_summarized_but_direct_dumps_show_attributes():
    from types import ModuleType

    driver = ModuleType('example_driver')
    driver.constants = list(range(1000))
    text = render_text({'driver': driver}, color=False)
    assert '<module example_driver>' in text
    assert 'constants' not in text
    assert 'constants' in render_text(driver, color=False)


def test_inspect_sqlalchemy_result_bounded():
    sqlalchemy = pytest.importorskip('sqlalchemy')
    import signal

    from pydump import inspect_value, render_text

    engine = sqlalchemy.create_engine('sqlite:///:memory:')
    with engine.connect() as conn:
        result = conn.execute(sqlalchemy.text('SELECT 1'))

        def count_nodes(node) -> int:
            return 1 + sum(count_nodes(child) for _, child in node.children)

        node = inspect_value(result)
        assert count_nodes(node) < 500

        def timeout(*_args):
            raise TimeoutError('render_text hung')

        signal.signal(signal.SIGALRM, timeout)
        signal.alarm(3)
        try:
            text = render_text(result, color=False)
        finally:
            signal.alarm(0)
        assert len(text) < 200_000


def test_pytest_literal_and_color(tmp_path):
    import os

    test = tmp_path / 'test_literal.py'
    test.write_text("from pydump import dd\ndef test_example():\n    dd('hi')\n")
    for color in ('yes', 'no'):
        env = os.environ.copy()
        env.pop('NO_COLOR', None)
        result = subprocess.run(
            [sys.executable, '-m', 'pytest', f'--color={color}', test.name],
            cwd=tmp_path, env=env, capture_output=True, text=True, check=False, timeout=30,
        )
        output = result.stdout + result.stderr
        assert result.returncode == 1, output
        assert '1 dump' in output and '_pytest.outcomes.Exit' not in output
        assert "'hi'" not in output and 'scalar' not in output
        if color == 'yes':
            assert '\x1b[38;2;86;219;58mhi' in output
        else:
            assert output.splitlines().count('"hi" // test_literal.py:3') == 1


def test_plugin_preserves_unrelated_pytest_exit_and_builtins(tmp_path):
    test = tmp_path / 'test_unrelated.py'
    test.write_text("""import builtins
import pytest
def test_exit():
    assert not hasattr(builtins, 'dd')
    pytest.exit('unrelated exit', returncode=7)
""")
    result = subprocess.run(
        [sys.executable, '-m', 'pytest', test.name], cwd=tmp_path,
        capture_output=True, text=True, check=False, timeout=30,
    )
    assert result.returncode == 7
    assert 'unrelated exit' in result.stdout + result.stderr


def test_mock_dump_shows_configured_children_without_calling_them():
    import asyncio
    from unittest.mock import AsyncMock, MagicMock, Mock

    users = AsyncMock()
    users.add = AsyncMock(side_effect=lambda user: user)
    users.get_by_email.return_value = None
    sessions = AsyncMock()
    sessions.revoke_all = AsyncMock(return_value=1)
    asyncio.run(sessions.revoke_all(1))
    users_text = render_text(users, color=False)
    sessions_text = render_text(sessions, color=False)
    assert '+add' in users_text and '+get_by_email' in users_text
    assert '+revoke_all' not in users_text and '+add' not in sessions_text
    assert '+revoke_all => AsyncMock (calls=1, awaits=1)' in sessions_text
    users.add.assert_not_called()
    sessions.revoke_all.assert_awaited_once_with(1)
    for mock in (MagicMock(spec=dict), Mock(spec=dict), AsyncMock(spec=list)):
        children = dict(vars(mock)['_mock_children'])
        assert 'calls=0' in render_text(mock, color=False)
        assert vars(mock)['_mock_children'] == children
        assert mock.mock_calls == []


def test_nested_calls_do_not_relabel_dump_arguments():
    from pydump.core import _call_arg_names

    assert _call_arg_names('dd(users, len(items), session)') == ['users', 'len(…)', 'session']
    assert _call_arg_names('print(render_text(users, sessions))') == ['users', 'sessions']


def test_repeated_pytest_runs_release_mocks_and_restore_cli(tmp_path):
    (tmp_path / 'test_inner.py').write_text("""import os
import weakref
from unittest.mock import AsyncMock
import pytest
from pydump import dd
from probe import refs

def stop(phase):
    if phase in os.environ['DUMP_PHASE'].split(','):
        value = AsyncMock()
        refs.append(weakref.ref(value))
        dd(value)

@pytest.fixture
def service():
    stop('setup')
    yield
    stop('teardown')

def test_one(service):
    stop('call')
""")
    (tmp_path / 'probe.py').write_text("""import gc
import os
import sys
import pytest
from pydump import dd

refs = []
if __name__ == '__main__':
    sys.modules['probe'] = sys.modules[__name__]
    for phase in ('call', 'setup', 'teardown', 'call,teardown'):
        os.environ['DUMP_PHASE'] = phase
        previous = 'outer test' if phase == 'setup' else None
        if previous:
            os.environ['PYTEST_CURRENT_TEST'] = previous
        else:
            os.environ.pop('PYTEST_CURRENT_TEST', None)
        assert pytest.main(['test_inner.py', '-q']) == 1
        gc.collect()
        assert os.getenv('PYTEST_CURRENT_TEST') == previous
        assert all(ref() is None for ref in refs)
    assert len(refs) == 5
    try:
        dd('back to CLI')
    except SystemExit as exc:
        assert exc.code == 1
    else:
        raise AssertionError('missing CLI exit')
""")
    result = subprocess.run(
        [sys.executable, 'probe.py'], cwd=tmp_path,
        capture_output=True, text=True, check=False, timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'back to CLI' in result.stderr
