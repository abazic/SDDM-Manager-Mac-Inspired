"""Digit height and thickness settings reach the theme override."""
import unittest

from adwaita_sddm_manager.theme_config import SettingsValidationError
from adwaita_sddm_manager.theme_config_writer import serialize_theme_config


class ClockShapeTests(unittest.TestCase):
    def test_values_are_written(self):
        text = serialize_theme_config(
            {"lock_screen": {"clock_stretch": 300, "clock_thickness": 12}}
        )
        self.assertIn("clockStretch=300\n", text)
        self.assertIn("clockThickness=12\n", text)

    def test_default_style_is_original_font(self):
        self.assertIn("clockStyle=font\n", serialize_theme_config({}))

    def test_tall_style_and_invalid_style(self):
        text = serialize_theme_config({"lock_screen": {"clock_style": "tall"}})
        self.assertIn("clockStyle=tall\n", text)
        text = serialize_theme_config({"lock_screen": {"clock_style": "stretched"}})
        self.assertIn("clockStyle=stretched\n", text)
        with self.assertRaises(SettingsValidationError):
            serialize_theme_config({"lock_screen": {"clock_style": "x"}})

    def test_out_of_range_is_rejected(self):
        for lock in ({"clock_stretch": 500}, {"clock_thickness": 2}):
            with self.assertRaises(SettingsValidationError):
                serialize_theme_config({"lock_screen": lock})


if __name__ == "__main__":
    unittest.main()
