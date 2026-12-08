"""Tests for safe SDDM theme configuration generation."""

import tempfile
import unittest
from pathlib import Path

from adwaita_sddm_manager.theme_config import SettingsValidationError
from adwaita_sddm_manager.theme_config_writer import (
    serialize_theme_config,
    write_theme_config,
)


class ThemeConfigWriterTests(unittest.TestCase):
    def test_serializes_only_allowlisted_theme_keys(self):
        output = serialize_theme_config({
            "lock_screen": {
                "clock_size": 110,
                "clock_position": "top",
                "clock_font": "Inter",
                "clock_weight": "bold",
                "message_enabled": True,
                "message": "Hello",
            },
            "user_picture": {"enabled": False},
            "login_options": {"presentation": "Username and password"},
            "power_options": {"sleep": False, "restart": True, "shutdown": True},
            "arbitrary_root_key": "must not leak",
        })
        self.assertIn("[General]\n", output)
        self.assertIn("clockSize=110\n", output)
        self.assertIn("clockPosition=top\n", output)
        self.assertIn("clockFont=Inter\n", output)
        self.assertIn("clockWeight=bold\n", output)
        self.assertIn("messageEnabled=true\n", output)
        self.assertIn("showUserPictures=false\n", output)
        self.assertIn("showSleep=false\n", output)
        self.assertIn("loginPresentation=Username and password\n", output)
        self.assertNotIn("arbitrary_root_key", output)

    def test_encodes_multiline_message_as_ini_escape(self):
        output = serialize_theme_config({"lock_screen": {"message": "Line one\nLine two"}})
        self.assertIn("message=Line one\\nLine two\n", output)

    def test_writes_atomically_to_existing_user_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "theme.conf.user"
            result = write_theme_config(
                {"lock_screen": {"clock_size": 100}}, destination
            )
            self.assertEqual(result, destination)
            self.assertIn("clockSize=100", destination.read_text(encoding="utf-8"))
            self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
            self.assertEqual(
                [path.name for path in Path(directory).iterdir()],
                ["theme.conf.user"],
            )

    def test_rejects_wrong_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                write_theme_config({}, Path(directory) / "theme.conf")

    def test_rejects_system_directory(self):
        with self.assertRaises(ValueError):
            write_theme_config({}, "/etc/theme.conf.user")

    def test_rejects_invalid_settings_without_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "theme.conf.user"
            with self.assertRaises(SettingsValidationError):
                write_theme_config(
                    {"lock_screen": {"clock_size": 999}}, destination
                )
            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
