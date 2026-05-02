"""Background asyncio loop running in a dedicated thread.

GTK owns the main thread (GLib main loop). Tortoise ORM and the mail
clients are async, so we run a separate asyncio event loop in a daemon
thread and submit coroutines to it from GTK callbacks via :func:`submit`.

Result delivery back to GTK should go through :func:`GLib.idle_add` so UI
mutations happen on the main thread.
"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Coroutine
from concurrent.futures import Future
from typing import Any

_loop: asyncio.AbstractEventLoop | None = None
_thread: threading.Thread | None = None
_ready = threading.Event()


def start() -> None:
    global _loop, _thread
    if _loop is not None:
        return

    def _run() -> None:
        global _loop
        _loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_loop)
        _ready.set()
        _loop.run_forever()

    _thread = threading.Thread(target=_run, name="airletter-async", daemon=True)
    _thread.start()
    _ready.wait()


def stop() -> None:
    global _loop, _thread
    if _loop is None:
        return
    _loop.call_soon_threadsafe(_loop.stop)
    if _thread is not None:
        _thread.join(timeout=5)
    _loop = None
    _thread = None
    _ready.clear()


def submit(coro: Coroutine[Any, Any, Any]) -> Future:
    if _loop is None:
        raise RuntimeError("async runner not started — call start() first")
    return asyncio.run_coroutine_threadsafe(coro, _loop)
