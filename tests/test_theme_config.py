
import unittest

from adwaita_sddm_manager.theme_config import (
    SCHEMA_VERSION,
    SettingsValidationError,
    build_theme_config,
    default_theme_config,
)


class ThemeConfigTests(unittest.TestCase):
    def test_defaults_have_stable_schema(self):
        config = default_theme_config()

        self.assertEqual(SCHEMA_VERSION, 2)
        self.assertEqual(config["schema_version"], 2)
        self.assertEqual(config["lock_screen"]["clock_size"], 100)
        self.assertEqual(config["user_picture"]["size"], 80)
        self.assertTrue(config["power_options"]["restart"])
        self.assertTrue(config["power_options"]["shutdown"])

    def test_accepts_valid_settings(self):
        config = build_theme_config({
            "lock_screen": {
                "wallpaper": "/home/testuser/Pictures/login.jpg",
                "clock_enabled": False,
                "clock_size": 108,
            },
            "user_picture": {
                "enabled": False,
                "size": 96,
            },
            "power_options": {
                "restart": False,
                "shutdown": True,
            },
        })

        self.assertEqual(config["lock_screen"]["clock_size"], 108)
        self.assertFalse(config["lock_screen"]["clock_enabled"])
        self.assertEqual(config["user_picture"]["size"], 96)
        self.assertFalse(config["user_picture"]["enabled"])
        self.assertFalse(config["power_options"]["restart"])

    def test_rejects_non_boolean_switch(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({
                "lock_screen": {"clock_enabled": "yes"}
            })

    def test_rejects_non_integer_clock_size(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({
                "lock_screen": {"clock_size": 100.5}
            })

    def test_rejects_out_of_range_clock_size(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({
                "lock_screen": {"clock_size": 999}
            })

    def test_rejects_out_of_range_avatar_size(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({
                "user_picture": {"size": 999}
            })

    def test_rejects_relative_wallpaper_path(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({
                "lock_screen": {"wallpaper": "wallpaper.jpg"}
            })

    def test_rejects_non_object_section(self):
        with self.assertRaises(SettingsValidationError):
            build_theme_config({
                "power_options": []
            })


if __name__ == "__main__":
    unittest.main()
