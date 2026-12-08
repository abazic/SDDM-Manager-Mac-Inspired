"""Unprivileged client for the narrowly scoped system apply helper."""

import json
import shutil
import subprocess
from pathlib import Path

from .preview import bundled_theme_directory


class ApplyError(RuntimeError):
    """Raised when the privileged apply operation cannot complete."""


_HELPER = Path("/usr/bin/adwaita-sddm-manager-apply-helper")
_PKEXEC = Path("/usr/bin/pkexec")


def _trusted_executable(path):
    try:
        info = path.stat()
    except OSError:
        return False
    return (
        path.is_file()
        and info.st_uid == 0
        and not (info.st_mode & 0o022)
    )


def _run_helper(arguments, runner=None):
    if not _trusted_executable(_PKEXEC):
        raise ApplyError("pkexec was not found or is not a trusted system executable.")
    if not _trusted_executable(_HELPER):
        raise ApplyError(
            "The system apply helper is not installed. Reinstall the application "
            "using its system package before applying changes."
        )

    command = [str(_PKEXEC), str(_HELPER), *arguments]
    execute = runner or subprocess.run
    try:
        result = execute(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except subprocess.TimeoutExpired as error:
        raise ApplyError("The apply operation timed out.") from error
    except OSError as error:
        raise ApplyError(f"Could not start the authorization helper: {error}") from error

    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        if result.returncode == 126:
            detail = detail or "Authorization was cancelled."
        raise ApplyError(detail or "The system apply operation failed.")

    return (result.stdout or "").strip() or "MacTahoe theme applied successfully."


def apply_theme(settings, theme_source=None, runner=None):
    """Ask PolicyKit to install and activate the managed theme derivative."""
    source = Path(theme_source or bundled_theme_directory()).expanduser().resolve()
    payload = json.dumps(settings, separators=(",", ":"), ensure_ascii=False)
    return _run_helper(
        ["apply", "--source", str(source), "--settings-json", payload],
        runner=runner,
    )


def rollback_theme(runner=None):
    """Restore the previous managed theme and SDDM theme selection."""
    return _run_helper(["rollback"], runner=runner)
