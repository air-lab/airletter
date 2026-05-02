from pathlib import Path

from gi.repository import GLib


def user_data_dir() -> Path:
    path = Path(GLib.get_user_data_dir()) / "airletter"
    path.mkdir(parents=True, exist_ok=True)
    return path


def database_path() -> Path:
    return user_data_dir() / "airletter.db"
