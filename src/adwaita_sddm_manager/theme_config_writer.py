
"""Serialize validated settings into a MacTahoe theme override.

This writer is restricted to user-owned output directories. It never
installs themes or writes to SDDM system configuration locations.
"""

import os
import tempfile
from pathlib import Path

from .theme_config import build_theme_config


_SYSTEM_ROOTS = (
    Path("/etc"),
    Path("/usr"),
    Path("/var"),
    Path("/boot"),
    Path("/opt"),
)


def _is_within(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _validate_output_path(destination):
    path = Path(destination)

    if path.name != "theme.conf.user":
        raise ValueError(
            "destination filename must be theme.conf.user"
        )

    parent = path.parent.resolve(strict=True)

    if not parent.is_dir():
        raise ValueError("destination parent must be a directory")

    if parent.stat().st_uid != os.getuid():
        raise ValueError(
            "destination directory must be owned by the current user"
        )

    for root in _SYSTEM_ROOTS:
        if _is_within(parent, root):
            raise ValueError(
                "system directories are not allowed for preview output"
            )

    resolved = parent / path.name

    if resolved.is_symlink():
        raise ValueError(
            "destination must not be a symbolic link"
        )

    return resolved


def _ini_value(value):
    """Encode primitive values for Qt's QSettings INI reader."""
    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, int):
        return str(value)

    return value.replace("\\", "\\\\").replace("\n", "\\n")


def serialize_theme_config(settings):
    """Return a deterministic [General] MacTahoe theme override."""
    config = build_theme_config(settings)

    lock = config["lock_screen"]
    user = config["user_picture"]
    power = config["power_options"]

    values = []

    # Only override the bundled wallpaper when a custom path is selected.
    if lock["wallpaper"]:
        values.append(("background", lock["wallpaper"]))

    values.extend([
        ("showClock", lock["clock_enabled"]),
        ("clockSize", lock["clock_size"]),
        ("clockStyle", lock["clock_style"]),
        ("clockStretch", lock["clock_stretch"]),
        ("clockThickness", lock["clock_thickness"]),
        ("showUserPictures", user["enabled"]),
        ("avatarSize", user["size"]),
        ("showRestart", power["restart"]),
        ("showShutdown", power["shutdown"]),
    ])

    lines = ["[General]"]
    lines.extend(
        f"{key}={_ini_value(value)}"
        for key, value in values
    )

    return "\n".join(lines) + "\n"


def write_theme_config(settings, destination):
    """Atomically write theme.conf.user to an existing user-owned directory.

    The caller must choose an isolated preview directory. This function
    never creates parent directories or writes to system paths.
    """
    target = _validate_output_path(destination)
    content = serialize_theme_config(settings)

    fd, temporary_name = tempfile.mkstemp(
        prefix=".theme.conf.user.",
        suffix=".tmp",
        dir=target.parent,
    )
    temporary = Path(temporary_name)

    try:
        with os.fdopen(
            fd,
            "w",
            encoding="utf-8",
            newline="\n",
        ) as stream:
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
