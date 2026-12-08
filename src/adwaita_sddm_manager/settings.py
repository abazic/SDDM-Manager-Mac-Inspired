"""Small user-owned JSON settings store for the UI prototype."""

import json
import os
from pathlib import Path

DEFAULTS = {
    "schema_version": 1,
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
}


class SettingsStore:
    def __init__(self):
        config_home = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        self.path = config_home / "adwaita-sddm-manager" / "settings.json"
        self.data = self._load()

    def _load(self):
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(loaded, dict):
                return json.loads(json.dumps(DEFAULTS))
            return self._merge_defaults(loaded)
        except (OSError, ValueError):
            return json.loads(json.dumps(DEFAULTS))

    @staticmethod
    def _merge_defaults(loaded):
        result = json.loads(json.dumps(DEFAULTS))
        for section, values in loaded.items():
            if section in result and isinstance(values, dict):
                result[section].update(values)
        return result

    def get(self, section, key):
        return self.data[section][key]

    def set(self, section, key, value):
        self.data[section][key] = value
        self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".json.tmp")
        temporary.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)
