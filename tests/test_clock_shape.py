"""Clock style and digit height settings reach the theme override."""
import unittest

from adwaita_sddm_manager.settings import SettingsStore
from adwaita_sddm_manager.theme_config import SettingsValidationError
from adwaita_sddm_manager.theme_config_writer import serialize_theme_config


class ClockShapeTests(unittest.TestCase):
    def test_height_is_written(self):
        text = serialize_theme_config({"lock_screen": {"clock_stretch": 300}})
        self.assertIn("clockStretch=300\n", text)
        self.assertNotIn("clockThickness", text)

    def test_default_style_is_original_font(self):
        self.assertIn("clockStyle=font\n", serialize_theme_config({}))

    def test_styles_and_invalid_style(self):
        text = serialize_theme_config({"lock_screen": {"clock_style": "stretched"}})
        self.assertIn("clockStyle=stretched\n", text)
        for bad in ("x", "tall"):
            with self.assertRaises(SettingsValidationError):
                serialize_theme_config({"lock_screen": {"clock_style": bad}})

    def test_out_of_range_is_rejected(self):
        with self.assertRaises(SettingsValidationError):
            serialize_theme_config({"lock_screen": {"clock_stretch": 500}})

    def test_saved_tall_style_migrates_to_stretched(self):
        loaded = {"lock_screen": {"clock_style": "tall", "clock_thickness": 12}}
        result = SettingsStore._migrate(loaded)
        self.assertEqual(result["lock_screen"]["clock_style"], "stretched")
        self.assertNotIn("clock_thickness", result["lock_screen"])


if __name__ == "__main__":
    unittest.main()
