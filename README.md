# Airletter

A personal GTK4 + libadwaita mail client, written in Python. This README
explains how the project is laid out, why each piece exists, and how to
extend it without painting yourself into a corner.

## Tech stack

| Concern               | Choice                                    |
|-----------------------|-------------------------------------------|
| UI toolkit            | GTK 4 + libadwaita (`Adw.Application`)    |
| Language bindings     | PyGObject ≥ 3.52                          |
| Persistence           | SQLite via Tortoise ORM + `aiosqlite`     |
| IMAP                  | `aioimaplib` (async, supports IDLE)       |
| SMTP                  | `aiosmtplib`                              |
| MIME parsing/building | stdlib `email`                            |
| OAuth2 (Gmail/MS)     | `authlib`                                 |
| Packaging             | `uv`, AppImage, Flatpak                   |
| Lint                  | `ruff`                                    |

## Project layout

```
airletter/
├── pyproject.toml           # project + uv + ruff config
├── src/airletter/
│   ├── __init__.py          # APP_ID, version
│   ├── __main__.py          # `python -m airletter` entry point
│   └── app/                 # all application code
│       ├── core/            # GTK app, window, lifecycle, async runner
│       ├── models/          # Tortoise ORM models (Account, Message, …)
│       ├── services/        # high-level orchestration (db, sync, …)
│       ├── sdk/             # thin wrappers over IMAP/SMTP/OAuth libs
│       ├── templates/
│       │   ├── screens/     # full-page views (inbox, compose, settings)
│       │   └── components/  # small reusable widgets (rows, avatars)
│       └── utils/           # cross-cutting helpers (paths, formatting)
├── data/                    # .desktop, AppStream metainfo, icons
├── docs/                    # development docs
└── packaging/
    ├── appimage/            # AppRun + build-appimage.sh
    └── flatpak/             # manifest + build-flatpak.sh
```

## Architecture

Airletter is a **layered** application. Dependencies flow in one direction:

```
templates ──▶ services ──▶ sdk ──▶ external systems (IMAP/SMTP/OAuth servers)
     │            │
     └─▶ models ◀─┘                (models are persisted state, owned by services)
                core ◀───────────── (lifecycle + threading orchestrate the rest)
                utils ◀──────────── (anyone can use, depends on nothing)
```

Each layer has a single responsibility:

### `app/core/` — application shell

Owns the things that exist exactly once per process:

- **`application.py`** — `Adw.Application` subclass. Drives `do_startup` /
  `do_shutdown`: starts the async runner, initialises the database,
  tears them down on exit.
- **`window.py`** — top-level `Adw.ApplicationWindow` with a
  `Adw.HeaderBar` (controls live in the title bar) and an
  `Adw.ToolbarView` whose content is whichever screen is active.
- **`async_runner.py`** — a daemon thread hosting an `asyncio` event
  loop. GTK owns the main thread; the runner lets us submit coroutines
  from GTK callbacks (`async_runner.submit(coro)`) and get back a
  `concurrent.futures.Future`.

### `app/models/` — persisted state

Pure Tortoise ORM models. Two rules:

1. **No GTK imports.** Models must be importable from a CLI / migration
   context.
2. **No business logic.** Methods on a model are limited to data-shape
   helpers (`__str__`, simple computed properties). Anything that
   coordinates side effects belongs in `services/`.

Adding a model is a four-step chore: define the class, export it from
`models/__init__.py`, add a placeholder migration when we adopt
`aerich`, and write a test (eventually).

### `app/services/` — orchestration

Services are the **only** layer screens are allowed to call. They are
async by convention (most of them touch the network or the database)
and they hide which sdk client and which model they touch.

Examples of services we will grow into here:

- `db.py` — Tortoise lifecycle + config (already exists)
- `account_manager.py` — CRUD over `Account`, credential storage
- `mail_sync.py` — fetch new UIDs over IMAP, persist to `Message`,
  emit "new mail" events
- `mail_send.py` — build a MIME message, send over SMTP, store in Sent
- `notifications.py` — desktop notifications via `Gio.Notification`

A service can depend on other services, models, sdk clients, and utils.
A service must **not** import from `templates/` or `core/`.

### `app/sdk/` — protocol clients

Thin wrappers over `aioimaplib`, `aiosmtplib`, and `authlib`. The point
of this layer is **substitutability**: if we swap `aioimaplib` for
something else later, only `sdk/imap.py` changes — the services keep
calling `imap.fetch_uids(...)` and don't notice.

Rules:

- One file per protocol (`imap.py`, `smtp.py`, `oauth.py`).
- Expose your own dataclasses for return values; don't leak library
  types upward.
- No state about *our* domain (Account, Message). The sdk takes a
  connection config and returns raw protocol-level results — services
  translate that into models.

### `app/templates/` — UI

Two folders, two roles:

- **`screens/`** — full-page views. One screen ≈ one route. The window
  swaps screens in/out of its `Adw.ToolbarView`. Examples:
  `empty_inbox.py` (already there), `inbox.py`, `message_view.py`,
  `compose.py`, `settings.py`, `account_setup.py`.
- **`components/`** — small reusable widgets composed by screens:
  `message_row.py`, `folder_list.py`, `search_bar.py`.

Conventions:

- A screen / component is a `Gtk.Widget` subclass (most often
  `Adw.Bin`, `Gtk.Box`, or `Adw.NavigationPage`).
- Imperative widget code is fine while the UI is small. When markup
  grows past ~one screen of code, pair the class with a `.ui` file
  (Blueprint or GtkBuilder XML) loaded via `Gtk.Template`.
- Screens **must not** call sdk clients directly — go through services.
- Screens never `await` directly on the GTK thread. To call a service:

  ```python
  fut = async_runner.submit(mail_sync.fetch_inbox(account_id))
  fut.add_done_callback(
      lambda f: GLib.idle_add(self._on_inbox_loaded, f.result())
  )
  ```

  `idle_add` re-enters the GTK main loop so widget mutation is safe.

### `app/utils/` — leaf helpers

Tiny pure-ish helpers with no project-internal dependencies:
`paths.py` (XDG locations), date formatting, address parsing helpers,
etc. If a util needs to import from `models/` or `services/`, it
belongs in `services/`.

## Threading model

GTK is single-threaded. Tortoise and the mail clients are async.
Bridging them is the single biggest source of bugs in apps like this,
so the rule is short and strict:

> **All UI code runs on the GTK main thread.**
> **All I/O runs on the asyncio thread owned by `async_runner`.**
> **Crossing happens only via `async_runner.submit(...)` and `GLib.idle_add(...)`.**

Pattern, every time:

```python
from gi.repository import GLib
from airletter.app.core import async_runner
from airletter.app.services import mail_sync

def on_refresh_clicked(self, _btn):
    fut = async_runner.submit(mail_sync.fetch_inbox(self.account_id))
    fut.add_done_callback(self._handle_fetch_result)

def _handle_fetch_result(self, fut):
    # Runs on the asyncio thread — bounce back to GTK before touching widgets.
    try:
        messages = fut.result()
    except Exception as exc:
        GLib.idle_add(self._show_error, str(exc))
        return
    GLib.idle_add(self._render_messages, messages)
```

Don't mix the two universes any other way. Don't call `loop.run_until_complete`
on the GTK thread. Don't touch widgets from a coroutine.

## Database

- Local SQLite at `$XDG_DATA_HOME/airletter/airletter.db` (inside a
  Flatpak: `~/.var/app/io.github.airletter.Airletter/data/airletter/`).
- Schema is auto-created at startup via `Tortoise.generate_schemas(safe=True)`
  while the model set is volatile.
- Once the schema stabilises we will switch to **`aerich`** for
  versioned migrations. Until then, treat schema changes as
  destructive: deleting `airletter.db` is the supported "downgrade".

Models live in `airletter.app.models` (registered under the Tortoise
app name `models`). When adding a model, also add it to
`models/__init__.py` so Tortoise's discovery sees it.

## Mail protocols

- **Receive** — `aioimaplib`. Use IMAP IDLE for push notifications;
  fall back to a periodic poll only as a safety net. Sync per-folder,
  remember the highest UID per `(account, folder)`.
- **Send** — `aiosmtplib`. Build messages with the stdlib `email`
  package (`EmailMessage`) — it handles MIME, multipart, encodings,
  and attachments correctly without hand-rolled headers.
- **Auth** — password where the provider still allows it; OAuth2 (via
  `authlib`) for Gmail and Microsoft. Store refresh tokens in the
  desktop Secret Service via `libsecret` (TODO), never in the SQLite
  database.

## Development

### System dependencies

See **[`docs/environment.md`](docs/environment.md)** for per-distro
install commands (Fedora, Ubuntu, Arch, openSUSE, Alpine, NixOS,
macOS, Windows/MSYS2).

### Run from source

```bash
uv sync
uv run airletter            # via the console script entry point
uv run python -m airletter  # equivalent
```

### Lint

```bash
uv run ruff check .
uv run ruff format .
```

### Tests

Not wired up yet. When added:

- `pytest` + `pytest-asyncio` for async services.
- Tortoise has a built-in test runner (`Tortoise.init_models` against
  an in-memory `sqlite://:memory:`).
- Headless GTK tests use `xvfb-run` in CI.

## Packaging

### Flatpak (recommended for daily use)

The Flatpak runtime (`org.gnome.Platform//47`) already ships GTK4,
libadwaita, and PyGObject — so this build path needs **no system dev
headers**.

```bash
sudo dnf install flatpak flatpak-builder
flatpak remote-add --if-not-exists --user flathub \
    https://flathub.org/repo/flathub.flatpakrepo
flatpak install --user flathub org.gnome.Platform//47 org.gnome.Sdk//47

./packaging/flatpak/build-flatpak.sh
flatpak run io.github.airletter.Airletter
```

For Flathub submission, replace the `--share=network` build option in
the manifest with vendored deps generated by `flatpak-pip-generator`.

### AppImage

```bash
./packaging/appimage/build-appimage.sh    # produces ./Airletter-x86_64.AppImage
```

The script bundles the host's Python + GTK4 + libadwaita stack via
`ldd`. For an AppImage that runs on other distros, build inside a
clean Ubuntu 22.04 container (older glibc → wider compatibility).

## Recommendations: how to extend this app well

These are deliberate guardrails, not arbitrary style points. Most exist
because the alternative bites you later.

### 1. Respect the layer boundaries

The fastest way to ruin this codebase is to call an sdk client from a
screen because "it's just one IMAP call". Do it once and the next
person doubles down. Always go screen → service → sdk.

### 2. Async stays async, sync stays sync

Never call `asyncio.run` from a GTK callback. Never block on
`fut.result()` on the main thread (the one place we do — startup DB
init in `core/application.py` — is a deliberate exception during
window-less startup).

### 3. Keep models dumb

A model is a row. Behaviour that touches more than one row, or any I/O,
goes in a service. This keeps the schema legible and makes models
trivially testable.

### 4. One screen per route

Resist the urge to build a `MultiPurposeView` that switches modes via
flags. Two screens with shared components are easier to reason about
than one screen with a mode enum.

### 5. Components over inheritance

When two screens share UI, extract a component. Don't make one screen
subclass another to "reuse" — Gtk widget hierarchies make subclass
chains painful.

### 6. Cancel things

Long-running async work (IMAP IDLE, large fetches) must be cancellable.
Hold the `Future` returned by `async_runner.submit`, call
`fut.cancel()` on screen teardown. Tortoise queries inside the coro
should respect `asyncio.CancelledError`.

### 7. Don't store secrets in SQLite

Use the Secret Service / libsecret for tokens and passwords. The DB is
backed up, synced, and grep'd by tools the user trusts to *not* leak
secrets.

### 8. Prefer libadwaita widgets

`Adw.NavigationView`, `Adw.PreferencesPage`, `Adw.StatusPage`,
`Adw.MessageDialog` give you GNOME HIG behaviour for free. Reach for
plain `Gtk.*` only when libadwaita doesn't cover the case.

### 9. Use GResource when UI files multiply

Once we have several `.ui` files, compile them into a `.gresource`
bundle and load via `Gio.resources_register`. This keeps templates
loadable from the AppImage / Flatpak without filesystem path tricks.

### 10. Treat the Flatpak build as the canonical environment

It is the most reproducible: same GTK version, same libadwaita,
same Python. If something works in `uv run` but not in Flatpak, the
Flatpak version is the one users will see — fix it there.

## License

TBD. Pick before first public release.
