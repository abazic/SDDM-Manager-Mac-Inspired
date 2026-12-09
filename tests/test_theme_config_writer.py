
import tempfile
import unittest
from pathlib import Path

from adwaita_sddm_manager.theme_config import SettingsValidationError
from adwaita_sddm_manager.theme_config_writer import (
    serialize_theme_config,
    write_theme_config,
)


class ThemeConfigWriterTests(unittest.TestCase):
    def test_serializes_only_allowlisted_mactahoe_keys(self):
        output = serialize_theme_config({
            "lock_screen": {
                "wallpaper": "",
                "clock_enabled": True,
                "clock_size": 108,
            },
            "user_picture": {
                "enabled": True,
                "size": 96,
            },
            "power_options": {
                "restart": False,
                "shutdown": True,
            },
        })

        self.assertEqual(
            output,
            "[General]\n"
            "showClock=true\n"
            "clockSize=108\n"
            "clockStyle=font\n"
            "clockStretch=96\n"
            "clockThickness=17\n"
            "showUserPictures=true\n"
            "avatarSize=96\n"
            "showRestart=false\n"
            "showShutdown=true\n",
        )

        for obsolete in (
            "clockEnabled",
            "clockPosition",
            "clockFont",
            "messageEnabled",
            "loginPresentation",
            "showSleep",
        ):
            self.assertNotIn(obsolete, output)

    def test_custom_wallpaper_is_serialized(self):
        output = serialize_theme_config({
            "lock_screen": {
                "wallpaper": "/home/testuser/Pictures/login.jpg",
            },
        })

        self.assertIn(
            "background=/home/testuser/Pictures/login.jpg",
            output,
        )

    def test_empty_wallpaper_keeps_theme_default(self):
        output = serialize_theme_config({
            "lock_screen": {"wallpaper": ""},
        })

        self.assertNotIn("background=", output)

    def test_rejects_invalid_settings_without_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "theme.conf.user"

            with self.assertRaises(SettingsValidationError):
                write_theme_config({
                    "lock_screen": {"clock_size": 999},
                }, destination)

            self.assertFalse(destination.exists())

    def test_rejects_wrong_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "wrong.conf"

            with self.assertRaises(ValueError):
                write_theme_config({}, destination)

    def test_rejects_system_directory(self):
        with self.assertRaises((ValueError, OSError)):
            write_theme_config(
                {},
                Path("/etc/theme.conf.user"),
            )

    def test_writes_atomically_to_existing_user_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "theme.conf.user"

            result = write_theme_config({}, destination)

            self.assertEqual(result, destination)
            self.assertTrue(destination.is_file())
            self.assertEqual(
                destination.stat().st_mode & 0o777,
                0o600,
            )

            content = destination.read_text(encoding="utf-8")
            self.assertIn("showClock=true", content)
            self.assertIn("clockSize=100", content)


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

from adwaita_sddm_manager.theme_config import SettingsValidationError
from adwaita_sddm_manager.theme_config_writer import (
    serialize_theme_config,
    write_theme_config,
)


class ThemeConfigWriterTests(unittest.TestCase):
    def test_serializes_only_allowlisted_mactahoe_keys(self):
        output = serialize_theme_config({
            "lock_screen": {
                "wallpaper": "",
                "clock_enabled": True,
                "clock_size": 108,
            },
            "user_picture": {
                "enabled": True,
                "size": 96,
            },
            "power_options": {
                "restart": False,
                "shutdown": True,
            },
        })

        self.assertEqual(
            output,
            "[General]\n"
            "showClock=true\n"
            "clockSize=108\n"
            "clockStyle=font\n"
            "clockStretch=96\n"
            "clockThickness=17\n"
            "showUserPictures=true\n"
            "avatarSize=96\n"
            "showRestart=false\n"
            "showShutdown=true\n",
        )

        for obsolete in (
            "clockEnabled",
            "clockPosition",
            "clockFont",
            "messageEnabled",
            "loginPresentation",
            "showSleep",
        ):
            self.assertNotIn(obsolete, output)

    def test_custom_wallpaper_is_serialized(self):
        output = serialize_theme_config({
            "lock_screen": {
                "wallpaper": "/home/testuser/Pictures/login.jpg",
            },
        })

        self.assertIn(
            "background=/home/testuser/Pictures/login.jpg",
            output,
        )

    def test_empty_wallpaper_keeps_theme_default(self):
        output = serialize_theme_config({
            "lock_screen": {"wallpaper": ""},
        })

        self.assertNotIn("background=", output)

    def test_rejects_invalid_settings_without_creating_output(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "theme.conf.user"

            with self.assertRaises(SettingsValidationError):
                write_theme_config({
                    "lock_screen": {"clock_size": 999},
                }, destination)

            self.assertFalse(destination.exists())

    def test_rejects_wrong_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "wrong.conf"

            with self.assertRaises(ValueError):
                write_theme_config({}, destination)

    def test_rejects_system_directory(self):
        with self.assertRaises((ValueError, OSError)):
            write_theme_config(
                {},
                Path("/etc/theme.conf.user"),
            )

    def test_writes_atomically_to_existing_user_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "theme.conf.user"

            result = write_theme_config({}, destination)

            self.assertEqual(result, destination)
            self.assertTrue(destination.is_file())
            self.assertEqual(
                destination.stat().st_mode & 0o777,
                0o600,
            )

            content = destination.read_text(encoding="utf-8")
            self.assertIn("showClock=true", content)
            self.assertIn("clockSize=100", content)


if __name__ == "__main__":
    unittest.main()
