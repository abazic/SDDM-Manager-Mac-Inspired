import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adwaita_sddm_manager.apply_helper import (
    ApplyFailure,
    _copy_theme_tree,
    _validate_source,
    _write_managed_metadata,
)


def make_theme(directory):
    theme = Path(directory) / "theme"
    theme.mkdir()
    (theme / "Main.qml").write_text("import QtQuick\n", encoding="utf-8")
    (theme / "metadata.desktop").write_text(
        "[SddmGreeterTheme]\nName=Source\nDescription=Source\n"
        "MainScript=Main.qml\nTheme-Id=source\n",
        encoding="utf-8",
    )
    (theme / "theme.conf").write_text("[General]\n", encoding="utf-8")
    return theme


class ApplyHelperTests(unittest.TestCase):
    def test_validates_source_and_rejects_symlink_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            theme = make_theme(directory)
            self.assertEqual(_validate_source(theme, os.getuid()), theme.resolve())
            (theme / "linked").symlink_to(theme / "Main.qml")
            # The source metadata remains valid, but privileged copying rejects links.
            self.assertEqual(_validate_source(theme, os.getuid()), theme.resolve())
            destination = Path(directory) / "destination"
            destination.mkdir()
            with self.assertRaises(ApplyFailure):
                _copy_theme_tree(theme, destination)

    def test_managed_metadata_has_a_separate_theme_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            theme = make_theme(directory)
            _write_managed_metadata(theme)
            content = (theme / "metadata.desktop").read_text(encoding="utf-8")
            self.assertIn("Theme-Id=adwaita-sddm-manager-tahoe", content)
            self.assertIn("Name=Adwaita SDDM Manager Tahoe", content)
            self.assertNotIn("Theme-Id=source", content)


if __name__ == "__main__":
    unittest.main()
