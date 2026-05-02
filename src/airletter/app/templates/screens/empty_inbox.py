import gi

gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402


class EmptyInboxScreen(Adw.StatusPage):
    def __init__(self) -> None:
        super().__init__(
            icon_name="mail-unread-symbolic",
            title="Airletter",
            description="Your mailbox is empty.",
        )
