
"""Validated application-to-MacTahoe settings contract.

This module is independent of GTK, Qt, and SDDM. It validates the
settings shared by the UI, preview service, and future apply helper.
"""

SCHEMA_VERSION = 2

MIN_CLOCK_SIZE = 48
MAX_CLOCK_SIZE = 160
CLOCK_STYLES = ("font", "stretched", "tall")

# Both are percentages of the clock size.
MIN_CLOCK_STRETCH = 90
MAX_CLOCK_STRETCH = 400
MIN_CLOCK_THICKNESS = 8
MAX_CLOCK_THICKNESS = 24

MIN_AVATAR_SIZE = 40
MAX_AVATAR_SIZE = 160

MAX_WALLPAPER_PATH_LENGTH = 4096


class SettingsValidationError(ValueError):
    """Raised when settings cannot be represented safely by MacTahoe."""


def _require_bool(value, field):
    if not isinstance(value, bool):
        raise SettingsValidationError(f"{field} must be a boolean")
    return value


def _require_choice(value, field, choices):
    if value not in choices:
        raise SettingsValidationError(
            f"{field} must be one of: {', '.join(choices)}"
        )
    return value


def _require_int(value, field, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise SettingsValidationError(f"{field} must be an integer")

    if not minimum <= value <= maximum:
        raise SettingsValidationError(
            f"{field} must be between {minimum} and {maximum}"
        )

    return value


def _require_wallpaper(value):
    if not isinstance(value, str):
        raise SettingsValidationError("wallpaper must be text")

    if len(value) > MAX_WALLPAPER_PATH_LENGTH:
        raise SettingsValidationError("wallpaper path is too long")

    if any(ord(char) < 32 for char in value):
        raise SettingsValidationError(
            "wallpaper path contains control characters"
        )

    if value and not value.startswith("/"):
        raise SettingsValidationError(
            "wallpaper must be an absolute local path"
        )

    return value


def build_theme_config(settings):
    """Validate app settings and return the MacTahoe-facing data model."""
    if not isinstance(settings, dict):
        raise SettingsValidationError("settings must be an object")

    lock = settings.get("lock_screen", {})
    user = settings.get("user_picture", {})
    power = settings.get("power_options", {})

    for name, section in (
        ("lock_screen", lock),
        ("user_picture", user),
        ("power_options", power),
    ):
        if not isinstance(section, dict):
            raise SettingsValidationError(f"{name} must be an object")

    return {
        "schema_version": SCHEMA_VERSION,
        "lock_screen": {
            "wallpaper": _require_wallpaper(
                lock.get("wallpaper", "")
            ),
            "clock_enabled": _require_bool(
                lock.get("clock_enabled", True),
                "clock_enabled",
            ),
            "clock_size": _require_int(
                lock.get("clock_size", 100),
                "clock_size",
                MIN_CLOCK_SIZE,
                MAX_CLOCK_SIZE,
            ),
            "clock_style": _require_choice(
                lock.get("clock_style", "font"),
                "clock_style",
                CLOCK_STYLES,
            ),
            "clock_stretch": _require_int(
                lock.get("clock_stretch", 96),
                "clock_stretch",
                MIN_CLOCK_STRETCH,
                MAX_CLOCK_STRETCH,
            ),
            "clock_thickness": _require_int(
                lock.get("clock_thickness", 17),
                "clock_thickness",
                MIN_CLOCK_THICKNESS,
                MAX_CLOCK_THICKNESS,
            ),
        },
        "user_picture": {
            "enabled": _require_bool(
                user.get("enabled", True),
                "user_picture.enabled",
            ),
            "size": _require_int(
                user.get("size", 80),
                "user_picture.size",
                MIN_AVATAR_SIZE,
                MAX_AVATAR_SIZE,
            ),
        },
        "power_options": {
            "restart": _require_bool(
                power.get("restart", True),
                "power_options.restart",
            ),
            "shutdown": _require_bool(
                power.get("shutdown", True),
                "power_options.shutdown",
            ),
        },
    }


def default_theme_config():
    """Return a fresh default MacTahoe configuration."""
    return build_theme_config({
        "lock_screen": {
            "wallpaper": "",
            "clock_enabled": True,
            "clock_size": 100,
            "clock_style": "font",
            "clock_stretch": 96,
            "clock_thickness": 17,
        },
        "user_picture": {
            "enabled": True,
            "size": 80,
        },
        "power_options": {
            "restart": True,
            "shutdown": True,
        },
    })
