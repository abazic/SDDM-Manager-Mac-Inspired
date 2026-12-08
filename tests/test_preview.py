"""Unit tests for the isolated preview service."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from adwaita_sddm_manager.preview import start_preview


def make_theme(parent):
    theme = Path(parent) / "source"
    theme.mkdir()
    (theme / "Main.qml").write_text("import QtQuick\n", encoding="utf-8")
    (theme / "metadata.desktop").write_text(
        "[SddmGreeterTheme]\nMainScript=Main.qml\nConfigFile=theme.conf\nQtVersion=6\n",
        encoding="utf-8",
    )
    (theme / "theme.conf").write_text("[General]\n", encoding="utf-8")
    return theme


class PreviewTests(unittest.TestCase):
    def test_private_copy_override_and_test_mode_command(self):
        with tempfile.TemporaryDirectory() as directory:
            process = Mock()
            process.poll.return_value = None
            popen = Mock(return_value=process)
            session = start_preview(
                {"lock_screen": {"clock_size": 108}},
                theme_source=make_theme(directory),
                greeter_binary="/usr/bin/sddm-greeter-qt6",
                popen=popen,
            )
            root = session.theme_directory.parent
            try:
                self.assertTrue((session.theme_directory / "Main.qml").is_file())
                self.assertIn(
                    "clockSize=108",
                    (session.theme_directory / "theme.conf.user").read_text(),
                )
                args, kwargs = popen.call_args
                self.assertEqual(
                    args[0][:3],
                    ["/usr/bin/sddm-greeter-qt6", "--test-mode", "--theme"],
                )
                self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
                self.assertTrue(kwargs["start_new_session"])
                self.assertTrue(session.is_running)
            finally:
                session.close()
            self.assertFalse(root.exists())
            process.terminate.assert_called_once()
            process.wait.assert_called_once_with(timeout=3)

    def test_missing_binary_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("adwaita_sddm_manager.preview.shutil.which", return_value=None):
                with self.assertRaises(FileNotFoundError):
                    start_preview({}, theme_source=make_theme(directory), popen=Mock())

    def test_symlink_in_theme_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            theme = make_theme(directory)
            (theme / "linked.qml").symlink_to(theme / "Main.qml")
            with self.assertRaises(ValueError):
                start_preview(
                    {}, theme_source=theme,
                    greeter_binary="/usr/bin/sddm-greeter-qt6", popen=Mock()
                )

    def test_unresponsive_process_is_killed(self):
        with tempfile.TemporaryDirectory() as directory:
            process = Mock()
            process.poll.return_value = None
            process.wait.side_effect = [subprocess.TimeoutExpired("greeter", 3), 0]
            session = start_preview(
                {}, theme_source=make_theme(directory),
                greeter_binary="/usr/bin/sddm-greeter-qt6",
                popen=Mock(return_value=process),
            )
            session.close()
            process.kill.assert_called_once()
            self.assertEqual(process.wait.call_count, 2)


if __name__ == "__main__":
    unittest.main()
