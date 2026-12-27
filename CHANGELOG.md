# Changelog

## [0.2.7] - 2026-12-27

- Show Python variable names without adding a dollar sign to dump labels.
- Restore the previous pytest marker and release dump tracebacks after an early stop, including when a second dump happens in fixture cleanup.
- Show configured mock children, call and await counts without invoking mocked container methods.
- Keep labels aligned when a dump argument contains another function call.
- Display pytest dumps once with a single source location and terminal colors using the pydump pytest plugin.

## [0.2.6] - 2026-12-27

- Summarize nested Python modules by name so SQLAlchemy result dumps stay small. Direct module dumps still show public attributes.

## [0.2.5] - 2026-12-27

### Added
- In pytest tests and fixtures, `dd()` shows the dump with default capture and stops the session with exit code 1.

## [0.2.4] - 2026-08-12

### Added
- Bilingual documentation site (English + فارسی) on GitHub Pages

### Changed
- Project URLs: Homepage / Documentation → https://ardavanshamroshan.github.io/pydump/
- README links to docs, PyPI, and GitHub

## [0.2.3] - 2026-08-12

### Fixed
- README install docs: use PyPI package `pydump-dd` instead of local `../pydump` path

## [0.2.2] - 2026-08-12

### Added
- `inspect_value` max-depth cap (default 4) to avoid hangs on large objects (e.g. SQLAlchemy results)
- Dump tips: infer `$variable` names from `dd(...)` call site; show value kind and type alongside `file:line`
- MIT `LICENSE` file

### Changed
- PyPI distribution renamed to **`pydump-dd`** (`import pydump` unchanged)

## [0.2.1] - 2026-07-23

### Added
- Laravel-style global helpers: `import pydump` injects `dd` / `dump` into builtins
- `install_helpers()` to re-install builtins explicitly

### Changed
- Document Ruff `builtins = ["dd", "dump"]` and IDE import caveats for Laravel-style helpers
- `// file:line` tip placed on dump header line (after `[`), not after closing `]`
- `render_text(..., skip_packages=...)` for call-site tip filtering
- Functions, methods, and classes dump as structured objects (name, signature, module, bases)

### Notes
- Version bump: 0.2.0 → 0.2.1 (retag current main; prior `v0.2.0` pointed at older commit)

## [0.2.0] - 2026-07-23

### Notes
- Tag/release `v0.2.0` on GitHub; superseded by `v0.2.1` for full feature set on main

## [0.1.0] - 2026-07-22

### Added
- Initial release: terminal `dd` / `dump` / `render_text`
