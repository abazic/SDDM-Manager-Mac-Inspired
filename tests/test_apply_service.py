import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from adwaita_sddm_manager.apply_service import (
    ApplyError,
    _run_helper,
    apply_theme,
    rollback_theme,
)


class ApplyServiceTests(unittest.TestCase):
    @patch("adwaita_sddm_manager.apply_service._trusted_executable", return_value=True)
    def test_apply_calls_fixed_helper_without_a_shell(self, _trusted):
        runner = Mock(return_value=subprocess.CompletedProcess([], 0, "Applied", ""))
        result = apply_theme(
            {"lock_screen": {"clock_size": 110}},
            theme_source="/tmp/theme-source",
            runner=runner,
        )
        command = runner.call_args.args[0]
        self.assertEqual(command[:3], [
            "/usr/bin/pkexec",
            "/usr/bin/adwaita-sddm-manager-apply-helper",
            "apply",
        ])
        self.assertIn("--source", command)
        self.assertIn("--settings-json", command)
        self.assertEqual(result, "Applied")
        self.assertFalse(runner.call_args.kwargs.get("shell", False))

    @patch("adwaita_sddm_manager.apply_service._trusted_executable", return_value=True)
    def test_nonzero_exit_becomes_actionable_error(self, _trusted):
        runner = Mock(return_value=subprocess.CompletedProcess([], 1, "", "denied"))
        with self.assertRaisesRegex(ApplyError, "denied"):
            rollback_theme(runner=runner)

    @patch("adwaita_sddm_manager.apply_service._trusted_executable", return_value=False)
    def test_untrusted_pkexec_is_rejected(self, _trusted):
        with self.assertRaises(ApplyError):
            _run_helper(["rollback"], runner=Mock())


if __name__ == "__main__":
    unittest.main()
