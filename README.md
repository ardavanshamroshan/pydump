<div align="center">
  <img src="https://raw.githubusercontent.com/ardavanshamroshan/pydump/main/.github/readme/banner.png" alt="pydump terminal debugger" width="100%">
</div>

# pydump

Inspect Python values in your terminal. Use `dump()` when the script should continue and `dd()` when you want it to stop at the first unexpected value.

[English documentation](https://ardavanshamroshan.github.io/pydump/) · [فارسی](https://ardavanshamroshan.github.io/pydump/fa/) · [PyPI](https://pypi.org/project/pydump-dd/) · [GitHub releases](https://github.com/ardavanshamroshan/pydump/releases)

## Install 0.2.7 from GitHub Releases

```bash
python -m pip install https://github.com/ardavanshamroshan/pydump/releases/download/v0.2.7/pydump_dd-0.2.7-py3-none-any.whl
```

## Try it in a terminal

Use a Python 3.10+ virtual environment. Install `pydump-dd` and import `pydump`.

```bash
python -m pip install pydump-dd
```

Save the following as `debug.py` and run `python debug.py`.

```python
from pydump import dump

order = {"id": 17, "items": [{"sku": "A", "qty": 2}]}
dump(order)
print("Reached the next line")
```

The tree goes to standard error and the last line prints to standard output. Change the import to `from pydump import dd` and the call to `dd(order)` and run again. The program now stops with exit code 1 before the final print.

## Preview

<p align="center">
  <img src="docs/assets/images/pydump-dd-hero.jpg" width="820" alt="pydump terminal dump" />
</p>

<p align="center">
  <img src="docs/assets/images/pydump-dd-panel.jpg" width="720" alt="dict dump panel" />
</p>

```text
$ python debug.py

dict:4 [
  "id" => 1
  "author" => "Jane Doe"
  "title" => "Hello world"
  "tags" => list:3 [
    0 => "python"
    1 => "debug"
    2 => "pydump"
  ]
] // debug.py:12
```

Nested structures are **fully expanded** in the terminal — there is no collapse UI, so every level is printed.

## Introduction

`pydump` is the core debugging package in this family. Use it anywhere you run plain Python:

- scripts and one-off tools
- management commands
- tests and notebooks (careful with `dd()` — it exits)
- CI logs (`NO_COLOR=1` for plain text)

**pydd** builds on top of `pydump` for FastAPI, Flask, and Django (HTML dumps in the browser). Install [pydd-web](https://pypi.org/project/pydd-web/) for web apps or `pydump-dd` for terminal use.

## Installation

PyPI name: **`pydump-dd`**. Import name: `pydump`. Standalone — no web deps.

```bash
pip install pydump-dd
```

### pip + venv

```bash
cd myapp
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install pydump-dd
python -m main
```

Example `main.py`:

```python
import pydump  # installs dd/dump as builtins (Laravel-style)

user = {"id": 1, "name": "Ada", "roles": ["admin", "editor"]}

dump(user)   # stderr, keep running — no from-import needed
dd(user)     # stderr, then exit 1
```

Or explicit import still works: `from pydump import dd, dump`.

Expected output:

```text
dict:3 [
  "id" => 1
  "name" => "Ada"
  "roles" => list:2 [
    0 => "admin"
    1 => "editor"
  ]
] // main.py:5
```

### uv

```bash
cd myapp
uv add pydump-dd
uv run main.py
```

`pyproject.toml`:

```toml
[project]
dependencies = ["pydump-dd>=0.2.2"]
```

### Install into the pydump repo itself (development)

```bash
cd /path/to/pydump
pip install -e .
# or
uv pip install -e ".[dev]"
uv run pytest -q
```

## Usage

### Quick start

```python
from pydump import dd, dump

user = {"id": 1, "name": "Ada", "roles": ["admin", "editor"]}

dump(user)   # print to stderr, keep running
dd(user)     # print to stderr, then exit with code 1
```

### Multiple values

```python
from pydump import dd

dd(post, request_id=42, user=current_user)
```

Positional arguments each get a dump block. Keyword arguments are labeled.

### Render without side effects

```python
from pydump import render_text

text = render_text({"ok": True}, color=False)
log.debug(text)
```

### Configure project root for `//` tips

```python
from pathlib import Path
from pydump import configure, dd

configure(project_root=Path(__file__).resolve().parent)
dd(some_value)  # tips like // app/views.py:88
```

### Environment

| Variable | Effect |
|----------|--------|
| `NO_COLOR=1` | Disable ANSI colors |
| `FORCE_COLOR=1` | Force ANSI even when stderr is not a TTY |

## Debugging pytest tests

Call `dd()` in a test or fixture and run `python -m pytest` as usual.
Pytest shows the values and source location, then stops the session with exit code 1.
`pydump-dd` 0.2.7 includes a pytest plugin that
prints each value once after the summary. Named values retain their labels
and the first value shows the call site. With plugin autoload disabled, pytest
shows the dump in its ordinary exit message instead.

```python
from pydump import dd

def test_profile():
    profile = {"name": "Alice"}
    dd(profile)
```

Use `dump()` to continue running tests. Normal pytest output capture applies to `dump()`.

## API

| Function | Description |
|----------|-------------|
| `dump(*args, **kwargs)` | Write formatted dump to **stderr**, continue execution |
| `dd(*args, **kwargs)` | Show the dump and stop pytest or raise `SystemExit(1)` in a script |
| `render_text(*args, color=None, **kwargs)` | Return dump string; no I/O, no exit |
| `configure(project_root=...)` | Base path for relative `// file:line` tips |
| `install_helpers()` | Inject `dd` / `dump` into builtins (auto on `import pydump`) |

After `import pydump`, call `dd(...)` / `dump(...)` anywhere without a per-file import.

Runtime inject ≠ static name. Ruff / Pyright / PyCharm do not see `builtins.dd` from `install_helpers()`. For Ruff, add to the consumer `pyproject.toml`:

```toml
[tool.ruff]
builtins = ["dd", "dump"]
```

For IDE type checkers, prefer `from pydump import dd, dump` (or a `TYPE_CHECKING` import). Do not replace typeshed with a full `builtins.pyi`.

Lower-level helpers (for custom formatters):

| Symbol | Description |
|--------|-------------|
| `inspect_value(value)` | Walk a value → `DumpNode` tree |
| `DumpNode` | Dataclass representing one dump fragment |
| `set_project_root(path)` | Same as `configure` at module level |

## Advantages

- **Zero dependencies** — stdlib only, easy to vendor and ship
- **Terminal-first** — full tree expansion, no fake collapse in logs
- **Readable structure** — `"key" => value` layout, typed labels (`dict:3`, `list:2`)
- **Call-site tips** — see where `dd()` was invoked
- **ANSI colors** — optional, respects `NO_COLOR`
- **Small surface** — four public functions for most use cases
- **Laravel-style helpers** — `import pydump` once, then `dd` / `dump` as builtins
- **Shared core** — same `DumpNode` tree powers `pydd` HTML output

## Disadvantages

- **No HTML** — browser dumps require `pydd`
- **`dd()` stops the process** — like `sys.exit(1)` after printing; not for production error handling
- **Dynamic builtins vs checkers** — Ruff needs `builtins = ["dd", "dump"]`; IDEs need an explicit or `TYPE_CHECKING` import
- **No syntax highlighting** — terminal output is colored text, not source-highlighted code
- **Depth** — very deep or cyclic structures show recursion markers; extremely large objects can produce long output
- **Object introspection** — public `__dict__` / `__slots__` only; private attrs and callables on instances are skipped by design

## Relationship to pydd

```
pydump   → terminal (this package)
pydd     → pydump + HTML + FastAPI / Flask / Django
```

Installing `pydd` automatically installs `pydump`. For CLI-only projects, depend on `pydump` directly.

## License

MIT
