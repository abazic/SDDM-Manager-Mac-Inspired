"""Isolated SDDM greeter preview lifecycle."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .theme_config_writer import write_theme_config

_REQUIRED = ("Main.qml", "metadata.desktop", "theme.conf")


def bundled_theme_directory():
    override = os.environ.get("ADWAITA_SDDM_THEME_DIR")
    if override:
        return Path(override).expanduser()
    installed = Path("/usr/share/adwaita-sddm-manager/theme/mactahoe")
    if installed.is_dir():
        return installed
    return Path(__file__).resolve().parents[2] / "theme" / "mactahoe"




def _copy_tree(source, destination):
    source = Path(source).resolve(strict=True)

    if not source.is_dir():
        raise ValueError("theme source must be a directory")

    destination.mkdir(mode=0o700)

    def copy_directory(src, dst):
        for entry in src.iterdir():
            target = dst / entry.name

            if entry.is_symlink():
                raise ValueError(
                    f"symlinks are not allowed in themes: {entry}"
                )

            if entry.is_dir():
                target.mkdir(mode=0o700)
                copy_directory(entry, target)

            elif entry.is_file():
                shutil.copy2(entry, target)

            else:
                raise ValueError(
                    f"unsupported theme file type: {entry.name}"
                )

    copy_directory(source, destination)

    missing = [
        name for name in _REQUIRED
        if not (destination / name).is_file()
    ]

    if missing:
        raise ValueError(
            "theme is missing required files: " + ", ".join(missing)
        )

class PreviewSession:
    def __init__(self, temporary_directory, theme_directory, process):
        self._temporary_directory = temporary_directory
        self.theme_directory = Path(theme_directory)
        self.process = process
        self._closed = False

    @property
    def is_running(self):
        return not self._closed and self.process.poll() is None

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=3)
        finally:
            self._temporary_directory.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()

def start_preview(settings, theme_source=None, greeter_binary=None, popen=None):
    """Launch the Qt 6 greeter against a private copy in test mode."""
    source = Path(theme_source) if theme_source is not None else bundled_theme_directory()
    binary = greeter_binary or shutil.which("sddm-greeter-qt6")
    if not binary:
        raise FileNotFoundError(
            "sddm-greeter-qt6 was not found; install the Qt 6 SDDM greeter package"
        )
    temporary = tempfile.TemporaryDirectory(prefix="adwaita-sddm-preview-")
    try:
        theme = Path(temporary.name) / "theme"
        _copy_tree(source, theme)
        write_theme_config(settings, theme / "theme.conf.user")
        factory = popen or subprocess.Popen
        process = factory(
            [str(binary), "--test-mode", "--theme", str(theme)],
            stdin=subprocess.DEVNULL,
            start_new_session=True,
        )
        return PreviewSession(temporary, theme, process)
    except Exception:
        temporary.cleanup()
        raise
