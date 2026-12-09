
"""User-owned JSON settings store."""

import json
import os
from pathlib import Path

DEFAULTS = {
    "schema_version": 2,
    "lock_screen": {
        "wallpaper": "",
        "clock_enabled": True,
        "clock_size": 100,
        "clock_style": "font",
        "clock_stretch": 96,
    },
    "user_picture": {
        "enabled": True,
        "size": 80,
    },
    "power_options": {
        "restart": True,
        "shutdown": True,
    },
}


class SettingsStore:
    def __init__(self):
        config_home = Path(
            os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")
        )
        self.path = config_home / "adwaita-sddm-manager" / "settings.json"
        self.data = self._load()

    @staticmethod
    def _copy_defaults():
        return json.loads(json.dumps(DEFAULTS))

    @classmethod
    def _migrate(cls, loaded):
        """Migrate supported values from older settings schemas."""
        result = cls._copy_defaults()

        if not isinstance(loaded, dict):
            return result

        old_lock = loaded.get("lock_screen", {})
        old_picture = loaded.get("user_picture", {})
        old_power = loaded.get("power_options", {})

        if isinstance(old_lock, dict):
            for key in (
                "wallpaper", "clock_enabled", "clock_size",
                "clock_style", "clock_stretch",
            ):
                if key in old_lock:
                    result["lock_screen"][key] = old_lock[key]
            # The drawn "tall" style was removed; its closest match is "stretched".
            if result["lock_screen"].get("clock_style") == "tall":
                result["lock_screen"]["clock_style"] = "stretched"

        if isinstance(old_picture, dict):
            if "enabled" in old_picture:
                result["user_picture"]["enabled"] = old_picture["enabled"]
            if "size" in old_picture:
                result["user_picture"]["size"] = old_picture["size"]

        if isinstance(old_power, dict):
            for key in ("restart", "shutdown"):
                if key in old_power:
                    result["power_options"][key] = old_power[key]

        return result

    def _load(self):
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return self._copy_defaults()

        return self._migrate(loaded)

    def get(self, section, key):
        return self.data[section][key]

    def set(self, section, key, value):
        if section not in self.data or key not in self.data[section]:
            raise KeyError(f"Unknown setting: {section}.{key}")

        self.data[section][key] = value
        self.save()

    def save(self):
        self.data["schema_version"] = 2
        self.path.parent.mkdir(parents=True, exist_ok=True)

        temporary = self.path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)
