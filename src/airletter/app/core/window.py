import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk  # noqa: E402

from airletter.app.templates.screens.empty_inbox import EmptyInboxScreen  # noqa: E402


class AirletterWindow(Adw.ApplicationWindow):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.set_title("Airletter")
        self.set_default_size(1100, 720)

        header = Adw.HeaderBar()

        menu_button = Gtk.MenuButton()
        menu_button.set_icon_name("open-menu-symbolic")
        header.pack_end(menu_button)

        compose_button = Gtk.Button.new_from_icon_name("mail-message-new-symbolic")
        compose_button.set_tooltip_text("Compose")
        header.pack_start(compose_button)

        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(header)
        toolbar_view.set_content(EmptyInboxScreen())

        self.set_content(toolbar_view)
