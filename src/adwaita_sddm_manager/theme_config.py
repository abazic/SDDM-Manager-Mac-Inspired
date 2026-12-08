"""Validated application-to-theme settings contract.

This module is deliberately independent of GTK, Qt, and SDDM so the same
validation can be used by the UI, preview service, and future apply helper.
It does not write system files or execute commands.
"""

from copy import deepcopy


SCHEMA_VERSION = 1
ALLOWED_WALLPAPER_MODES = {"Fill", "Fit", "Center"}
ALLOWED_CLOCK_POSITIONS = {"top", "center", "bottom"}
ALLOWED_CLOCK_WEIGHTS = {"light", "normal", "medium", "bold"}
ALLOWED_PRESENTATIONS = {"User list", "Username and password"}
MIN_CLOCK_SIZE = 48
MAX_CLOCK_SIZE = 160
MAX_MESSAGE_LENGTH = 1600
MAX_FONT_LENGTH = 96


class SettingsValidationError(ValueError):
    """Raised when settings cannot be represented safely by the theme."""


def _require_bool(value, field):
    if not isinstance(value, bool):
        raise SettingsValidationError(f"{field} must be a boolean")
    return value


def _require_choice(value, choices, field):
    if value not in choices:
        allowed = ", ".join(sorted(choices))
        raise SettingsValidationError(f"{field} must be one of: {allowed}")
    return value


def _require_text(value, field, max_length):
    if not isinstance(value, str):
        raise SettingsValidationError(f"{field} must be text")
    if len(value) > max_length:
        raise SettingsValidationError(f"{field} is too long")
    if any(ord(char) < 32 and char not in "\\n\\t" for char in value):
        raise SettingsValidationError(f"{field} contains control characters")
    return value


def build_theme_config(settings):
    """Validate app settings and return the stable, theme-facing data model."""
    if not isinstance(settings, dict):
        raise SettingsValidationError("settings must be an object")

    lock = settings.get("lock_screen", {})
    user = settings.get("user_picture", {})
    login = settings.get("login_options", {})
    power = settings.get("power_options", {})
    for name, section in (
        ("lock_screen", lock),
        ("user_picture", user),
        ("login_options", login),
        ("power_options", power),
    ):
        if not isinstance(section, dict):
            raise SettingsValidationError(f"{name} must be an object")

    wallpaper = _require_text(lock.get("wallpaper", ""), "wallpaper", 4096)
    if wallpaper and not wallpaper.startswith("/"):
        raise SettingsValidationError("wallpaper must be an absolute local path")

    clock_size = lock.get("clock_size", 92)
    if isinstance(clock_size, bool) or not isinstance(clock_size, int):
        raise SettingsValidationError("clock_size must be an integer")
    if not MIN_CLOCK_SIZE <= clock_size <= MAX_CLOCK_SIZE:
        raise SettingsValidationError(
            f"clock_size must be between {MIN_CLOCK_SIZE} and {MAX_CLOCK_SIZE}"
        )

    font = _require_text(lock.get("clock_font", "system-ui"), "clock_font", MAX_FONT_LENGTH)
    if not font.strip():
        raise SettingsValidationError("clock_font cannot be empty")

    message = _require_text(
        lock.get("message", ""), "message", MAX_MESSAGE_LENGTH
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "lock_screen": {
            "wallpaper": wallpaper,
            "wallpaper_mode": _require_choice(
                lock.get("wallpaper_mode", "Fill"),
                ALLOWED_WALLPAPER_MODES,
                "wallpaper_mode",
            ),
            "clock_enabled": _require_bool(
                lock.get("clock_enabled", True), "clock_enabled"
            ),
            "clock_position": _require_choice(
                lock.get("clock_position", "center"),
                ALLOWED_CLOCK_POSITIONS,
                "clock_position",
            ),
            "clock_font": font,
            "clock_weight": _require_choice(
                lock.get("clock_weight", "light"),
                ALLOWED_CLOCK_WEIGHTS,
                "clock_weight",
            ),
            "clock_size": clock_size,
            "message_enabled": _require_bool(
                lock.get("message_enabled", False), "message_enabled"
            ),
            "message": message,
        },
        "user_picture": {
            "enabled": _require_bool(user.get("enabled", True), "user_picture.enabled")
        },
        "login_options": {
            "presentation": _require_choice(
                login.get("presentation", "User list"),
                ALLOWED_PRESENTATIONS,
                "login_options.presentation",
            )
        },
        "power_options": {
            "sleep": _require_bool(power.get("sleep", True), "power_options.sleep"),
            "restart": _require_bool(power.get("restart", True), "power_options.restart"),
            "shutdown": _require_bool(
                power.get("shutdown", True), "power_options.shutdown"
            ),
        },
    }


def default_theme_config():
    """Return a fresh default theme configuration."""
    return build_theme_config(deepcopy({
        "lock_screen": {
            "wallpaper": "",
            "wallpaper_mode": "Fill",
            "clock_enabled": True,
            "clock_position": "center",
            "clock_font": "system-ui",
            "clock_weight": "light",
            "clock_size": 92,
            "message_enabled": False,
            "message": "",
        },
        "user_picture": {"enabled": True},
        "login_options": {"presentation": "User list"},
        "power_options": {"sleep": True, "restart": True, "shutdown": True},
    }))
