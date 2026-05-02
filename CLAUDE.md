# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Airletter is a GTK4 + libadwaita mail client in Python. The README is the authoritative architecture doc — read it before non-trivial changes. This file only highlights the load-bearing rules and the commands.

## Commands

Dependency + entry points (managed by `uv`):

```bash
uv sync                     # install/refresh deps from uv.lock
uv run airletter            # run the app (console script)
uv run python -m airletter  # equivalent
uv run ruff check .         # lint
uv run ruff format .        # format
```

No test suite is wired up yet (planned: `pytest` + `pytest-asyncio`, Tortoise against `sqlite://:memory:`, GTK under `xvfb-run`).

Packaging builds:

```bash
./packaging/flatpak/build-flatpak.sh
./packaging/appimage/build-appimage.sh
```

The Flatpak build is the canonical environment — if behavior diverges between `uv run` and Flatpak, fix it in Flatpak. System dev headers are not needed for the Flatpak path because `org.gnome.Platform//47` ships GTK4/libadwaita/PyGObject.

## Architecture — the rules that matter

Layers (`src/airletter/app/`) flow one direction: `templates → services → sdk → external`. `models` is persisted state owned by services; `core` is the app shell; `utils` is leaf-only.

Hard rules — violating these is what breaks this codebase:

1. **Screens never call `sdk/` directly.** Always `screen → service → sdk`. No "it's just one IMAP call" exceptions.
2. **GTK is single-threaded; I/O is async on a separate thread.** GTK code runs on the main thread; all `await`/network/DB runs on the asyncio loop owned by `app/core/async_runner.py`. Cross only via `async_runner.submit(coro)` (returns `concurrent.futures.Future`) and `GLib.idle_add(...)` to bounce results back. Never `asyncio.run` from a GTK callback. Never `fut.result()` on the main thread (the one exception is deliberate startup DB init in `core/application.py`). Never touch widgets from a coroutine.
3. **Models are dumb rows.** No GTK imports, no business logic, no I/O. Anything coordinating side effects → `services/`. When adding a model, also export from `models/__init__.py` (Tortoise discovery depends on it; app name is `models`).
4. **`sdk/` doesn't know about our domain.** One file per protocol (`imap.py`, `smtp.py`, `oauth.py`). Return your own dataclasses — don't leak `aioimaplib`/`aiosmtplib`/`authlib` types upward. This is the substitutability seam.
5. **Services must not import from `templates/` or `core/`.** They may depend on other services, models, sdk, utils.
6. **Cancel long-running async work.** Hold the `Future` from `async_runner.submit`, call `fut.cancel()` on screen teardown; coroutines must respect `asyncio.CancelledError` (matters for IMAP IDLE and large fetches).

## Persistence

- SQLite at `$XDG_DATA_HOME/airletter/airletter.db` (Flatpak: `~/.var/app/io.github.airletter.Airletter/data/airletter/`).
- Schema is auto-generated at startup via `Tortoise.generate_schemas(safe=True)` while models are volatile. **No migration tool yet** — schema changes are destructive; deleting `airletter.db` is the supported "downgrade". `aerich` will be adopted once the schema stabilises.
- Secrets (OAuth refresh tokens, passwords) must **not** go in SQLite — use libsecret / Secret Service (TODO).

## UI conventions

- Prefer libadwaita (`Adw.NavigationView`, `Adw.PreferencesPage`, `Adw.StatusPage`, `Adw.MessageDialog`) over plain `Gtk.*`.
- One screen per route — don't build mode-switching `MultiPurposeView` widgets. Share via components, not subclassing.
- Imperative widget code is fine for small UIs. Once a screen exceeds ~one screenful of code, pair it with a `.ui` file via `Gtk.Template`. Once multiple `.ui` files exist, bundle as GResource.
