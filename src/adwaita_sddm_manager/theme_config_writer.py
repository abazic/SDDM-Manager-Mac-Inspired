"""Serialize validated settings into an SDDM theme override.

The writer is intentionally limited to user-owned output directories. It
never installs themes or writes to SDDM's system configuration locations.
"""

import os
import tempfile
from pathlib import Path

from .theme_config import build_theme_config


_SYSTEM_ROOTS = (Path("/etc"), Path("/usr"), Path("/var"), Path("/boot"), Path("/opt"))


def _is_within(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _validate_output_path(destination):
    path = Path(destination)
    if path.name != "theme.conf.user":
        raise ValueError("destination filename must be theme.conf.user")
    parent = path.parent.resolve(strict=True)
    if not parent.is_dir():
        raise ValueError("destination parent must be a directory")
    if parent.stat().st_uid != os.getuid():
        raise ValueError("destination directory must be owned by the current user")
    for root in _SYSTEM_ROOTS:
        if _is_within(parent, root):
            raise ValueError("system directories are not allowed for preview output")
    resolved = parent / path.name
    if resolved.is_symlink():
        raise ValueError("destination must not be a symbolic link")
    return resolved


def _ini_value(value):
    """Encode values for Qt's QSettings INI reader."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return value.replace("\\", "\\\\").replace("\n", "\\n")


def serialize_theme_config(settings):
    """Return a deterministic [General] SDDM theme override string."""
    config = build_theme_config(settings)
    lock = config["lock_screen"]
    values = [
        ("wallpaper", lock["wallpaper"]),
        ("wallpaperMode", lock["wallpaper_mode"]),
        ("clockEnabled", lock["clock_enabled"]),
        ("clockPosition", lock["clock_position"]),
        ("clockFont", lock["clock_font"]),
        ("clockWeight", lock["clock_weight"]),
        ("clockSize", lock["clock_size"]),
        ("messageEnabled", lock["message_enabled"]),
        ("message", lock["message"]),
        ("showUserPictures", config["user_picture"]["enabled"]),
        ("loginPresentation", config["login_options"]["presentation"]),
        ("showSleep", config["power_options"]["sleep"]),
        ("showRestart", config["power_options"]["restart"]),
        ("showShutdown", config["power_options"]["shutdown"]),
    ]
    lines = ["[General]"]
    lines.extend(f"{key}={_ini_value(value)}" for key, value in values)
    return "\n".join(lines) + "\n"


def write_theme_config(settings, destination):
    """Atomically write theme.conf.user to an existing user-owned directory.

    The caller is responsible for choosing an isolated preview directory.
    This function does not create parent directories or touch system paths.
    """
    target = _validate_output_path(destination)
    content = serialize_theme_config(settings)
    fd, temporary_name = tempfile.mkstemp(
        prefix=".theme.conf.user.", suffix=".tmp", dir=target.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        directory_fd = os.open(target.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except Exception:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        raise
    return target
