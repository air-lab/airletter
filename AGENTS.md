# Repository Guidelines

## Project Structure & Module Organization

Airletter is a Python GTK4 + libadwaita mail client using a `src/` layout. Code lives in `src/airletter/app/`:

- `core/`: GTK shell, lifecycle, and async runner.
- `models/`: Tortoise ORM models. Keep these free of GTK and business logic.
- `services/`: orchestration for database, mail sync, sending, and side effects.
- `sdk/`: thin protocol wrappers for IMAP, SMTP, and OAuth libraries.
- `templates/screens/`: full-page UI views.
- `templates/components/`: reusable widgets.
- `utils/`: dependency-light helpers.

Metadata is in `pyproject.toml`, agent guidance is in [`CLAUDE.md`](./CLAUDE.md), app metadata/icons are in `data/`, development notes are in `docs/`, and packaging lives under `packaging/`.

## Build, Test, and Development Commands

- `uv sync`: install dependencies from `uv.lock`.
- `uv run airletter`: run the console entry point.
- `uv run python -m airletter`: run the module directly.
- `uv run ruff check .`: lint Python.
- `uv run ruff format .`: format Python.
- `./packaging/flatpak/build-flatpak.sh`: build Flatpak.
- `./packaging/appimage/build-appimage.sh`: build AppImage.

Flatpak is the canonical runtime target; fix Flatpak-specific breakage rather than relying only on `uv run`.

## Coding Style & Naming Conventions

Use Python 3.11+ and Ruff settings from `pyproject.toml`: line length `100`, target `py311`, rules `E`, `F`, `I`, `UP`, `B`, and `SIM`. Use 4-space indentation, `snake_case` for modules/functions, `PascalCase` for classes, and explicit imports.

Respect layer boundaries: UI screens call `services/`; services call `sdk/` and `models/`; `sdk/` must not know domain models. GTK mutation happens on the main thread; async I/O belongs on `app/core/async_runner.py`.

## Testing Guidelines

No test suite is currently wired. When adding tests, prefer `pytest` with `pytest-asyncio`, place tests under `tests/`, and name files `test_*.py`. Use in-memory SQLite (`sqlite://:memory:`). GTK tests should run under `xvfb-run`.

Until tests exist, run `uv run ruff check .` and smoke-test with `uv run airletter`.

## Commit & Pull Request Guidelines

Git history is unavailable in this checkout, so use concise imperative subjects, for example `Add account model validation`. Keep commits focused.

Pull requests should include a problem statement, change summary, manual test results, and screenshots or recordings for UI changes. Link issues when available. Call out schema changes because migrations are not configured.

## Security & Configuration Tips

Do not store OAuth refresh tokens or passwords in SQLite. Use the planned Secret Service/libsecret path for credentials. Local data is under `$XDG_DATA_HOME/airletter/airletter.db`; deleting it is the current reset path.
