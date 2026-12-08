"""Tests for the app-to-theme settings contract."""

import unittest

from adwaita_sddm_manager.theme_config import (
    SettingsValidationError,
    build_theme_config,
    default_theme_config,
)


class ThemeConfigTests(unittest.TestCase):
    def test_defaults_have_stable_schema(self):
        config = default_theme_config()
        self.assertEqual(config["schema_version"], 1)
        self.assertEqual(config["lock_screen"]["clock_size"], 92)
        self.assertEqual(config["login_options"]["presentation"], "User list")

    def test_legacy_ui_settings_are_accepted(self):
        config = build_theme_config({
            "lock_screen": {
                "wallpaper": "",
                "wallpaper_mode": "Fill",
                "clock_enabled": True,
                "clock_size": 104,
            },
            "user_picture": {"enabled": True},
            "login_options": {"presentation": "Username and password"},
            "power_options": {"sleep": True, "restart": False, "shutdown": True},
        })
        self.assertEqual(config["lock_screen"]["clock_size"], 104)
        self.assertFalse(config["power_options"]["restart"])

    def test_rejects_out_of_range_clock_size(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({"lock_screen": {"clock_size": 999}})

    def test_rejects_relative_wallpaper_path(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({"lock_screen": {"wallpaper": "../wallpaper.jpg"}})

    def test_rejects_unknown_enum(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({"lock_screen": {"clock_weight": "ultra-heavy"}})

    def test_rejects_non_string_enum(self):\n        with self.assertRaises(SettingsValidationError):\n            build_theme_config({"lock_screen": {"clock_weight": ["bold"]}})\n\n    def test_rejects_non_boolean_switch(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({"user_picture": {"enabled": "yes"}})

    def test_rejects_oversized_message(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({"lock_screen": {"message": "x" * 1601}})


if __name__ == "__main__":
    unittest.main()
