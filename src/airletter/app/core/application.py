import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio  # noqa: E402

from airletter import APP_ID  # noqa: E402
from airletter.app.core import async_runner  # noqa: E402
from airletter.app.core.window import AirletterWindow  # noqa: E402
from airletter.app.services import db  # noqa: E402


class AirletterApplication(Adw.Application):
    def __init__(self) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        async_runner.start()
        # Block until schema is ready — DB must exist before any window query.
        async_runner.submit(db.init()).result()

    def do_shutdown(self) -> None:
        try:
            async_runner.submit(db.close()).result(timeout=5)
        finally:
            async_runner.stop()
        Adw.Application.do_shutdown(self)

    def do_activate(self) -> None:
        window = self.props.active_window
        if window is None:
            window = AirletterWindow(application=self)
        window.present()
