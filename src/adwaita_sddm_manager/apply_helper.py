"""Restricted root helper for installing the managed SDDM theme.

This module is intended to run only through pkexec. It has no generic file
write or command execution interface: its only destinations are the
application-owned theme directory and one application-owned SDDM drop-in.
"""

import argparse
import configparser
import json
import os
import shutil
import stat
import sys
import tempfile
import time
from pathlib import Path

from .theme_config import build_theme_config
from .theme_config_writer import serialize_theme_config

THEME_ID = "adwaita-sddm-manager-tahoe"
THEME_NAME = "Adwaita SDDM Manager Tahoe"
THEMES_ROOT = Path("/usr/share/sddm/themes")
THEME_TARGET = THEMES_ROOT / THEME_ID
CONFIG_DIR = Path("/etc/sddm.conf.d")
CONFIG_NAME = "zzzzzzzz-adwaita-sddm-manager.conf"
CONFIG_TARGET = CONFIG_DIR / CONFIG_NAME
STATE_ROOT = Path("/var/lib/adwaita-sddm-manager")
BACKUP_ROOT = STATE_ROOT / "backups"
MAX_THEME_FILE_SIZE = 64 * 1024 * 1024
MAX_THEME_TOTAL_SIZE = 256 * 1024 * 1024
MAX_WALLPAPER_SIZE = 32 * 1024 * 1024
WALLPAPER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


class ApplyFailure(RuntimeError):
    """A safe apply operation could not be completed."""


def _set_root_ownership(path):
    """Set system ownership when privileged; keep pure helper tests unprivileged."""
    if os.geteuid() == 0:
        _set_root_ownership(path)


def _require_root():
    if os.geteuid() != 0:
        raise ApplyFailure("This helper must be launched through pkexec.")
    try:
        uid = int(os.environ["PKEXEC_UID"])
    except (KeyError, ValueError) as error:
        raise ApplyFailure("Could not identify the authorizing desktop user.") from error
    if uid <= 0:
        raise ApplyFailure("Invalid authorizing user.")
    return uid


def _ensure_real_directory(path, mode=0o755):
    path.mkdir(parents=True, exist_ok=True, mode=mode)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
        raise ApplyFailure(f"Expected a real directory: {path}")
    if info.st_uid != 0:
        raise ApplyFailure(f"System directory is not root-owned: {path}")


def _validate_source(source, uid):
    original = Path(source)
    if original.is_symlink():
        raise ApplyFailure("Theme source must not be a symbolic link.")
    try:
        resolved = original.resolve(strict=True)
    except OSError as error:
        raise ApplyFailure(f"Theme source cannot be read: {error}") from error

    info = resolved.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid not in (0, uid):
        raise ApplyFailure("Theme source must be a directory owned by this user or root.")
    if info.st_uid == 0 and info.st_mode & 0o022:
        raise ApplyFailure("Root-owned theme source must not be group/world writable.")

    required = ("Main.qml", "metadata.desktop", "theme.conf")
    for name in required:
        if not (resolved / name).is_file():
            raise ApplyFailure(f"Theme source is missing {name}.")

    metadata = configparser.ConfigParser(interpolation=None)
    try:
        with (resolved / "metadata.desktop").open(encoding="utf-8") as stream:
            metadata.read_file(stream)
    except (OSError, configparser.Error) as error:
        raise ApplyFailure(f"Theme metadata is invalid: {error}") from error

    if not metadata.has_section("SddmGreeterTheme"):
        raise ApplyFailure("Theme metadata has no SddmGreeterTheme section.")
    main_script = metadata.get("SddmGreeterTheme", "MainScript", fallback="Main.qml")
    if Path(main_script).name != main_script or not (resolved / main_script).is_file():
        raise ApplyFailure("Theme metadata references an invalid main QML file.")
    return resolved


def _copy_theme_tree(source, destination):
    total = 0
    for current, directories, filenames in os.walk(source, followlinks=False):
        current_path = Path(current)
        relative = current_path.relative_to(source)
        output_dir = destination / relative
        output_dir.mkdir(mode=0o755, parents=True, exist_ok=True)

        for directory in list(directories):
            item = current_path / directory
            info = item.lstat()
            if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
                raise ApplyFailure(f"Theme contains an unsafe directory entry: {item}")

        for filename in filenames:
            item = current_path / filename
            info = item.lstat()
            if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
                raise ApplyFailure(f"Theme contains an unsupported file: {item}")
            if info.st_size > MAX_THEME_FILE_SIZE:
                raise ApplyFailure(f"Theme file is too large: {item.name}")
            total += info.st_size
            if total > MAX_THEME_TOTAL_SIZE:
                raise ApplyFailure("Theme exceeds the total installation size limit.")
            target = output_dir / filename
            shutil.copyfile(item, target)
            os.chmod(target, 0o644)
            _set_root_ownership(target)
        os.chmod(output_dir, 0o755)
        _set_root_ownership(output_dir)


def _copy_wallpaper(settings, staging, uid):
    config = build_theme_config(settings)
    wallpaper = config["lock_screen"]["wallpaper"]
    if not wallpaper:
        return settings

    source = Path(wallpaper)
    if source.is_symlink():
        raise ApplyFailure("The selected wallpaper must not be a symbolic link.")
    try:
        info = source.stat()
    except OSError as error:
        raise ApplyFailure(f"Selected wallpaper cannot be read: {error}") from error

    if not stat.S_ISREG(info.st_mode) or info.st_uid not in (uid, 0):
        raise ApplyFailure("Wallpaper must be a regular file owned by this user or root.")
    if info.st_size <= 0 or info.st_size > MAX_WALLPAPER_SIZE:
        raise ApplyFailure("Wallpaper must be non-empty and no larger than 32 MiB.")
    suffix = source.suffix.lower()
    if suffix not in WALLPAPER_EXTENSIONS:
        raise ApplyFailure("Wallpaper format must be PNG, JPEG, WebP, or BMP.")

    destination_name = "custom-background" + suffix
    destination = staging / destination_name
    shutil.copyfile(source, destination)
    os.chmod(destination, 0o644)
    _set_root_ownership(destination)

    # The greeter runs as the sddm account; never point it into the user's home.
    theme_settings = json.loads(json.dumps(settings))
    theme_settings.setdefault("lock_screen", {})["wallpaper"] = ""
    return theme_settings, destination_name


def _write_managed_metadata(theme_directory):
    path = theme_directory / "metadata.desktop"
    content = path.read_text(encoding="utf-8")
    replacements = {
        "Name": THEME_NAME,
        "Description": "Managed MacTahoe derivative configured by Adwaita SDDM Manager",
        "Theme-Id": THEME_ID,
    }
    lines = content.splitlines()
    output = []
    seen = set()
    in_section = False
    for line in lines:
        if line.strip().startswith("[") and line.strip().endswith("]"):
            in_section = line.strip() == "[SddmGreeterTheme]"
        if in_section and "=" in line:
            key = line.split("=", 1)[0].strip()
            if key in replacements:
                output.append(f"{key}={replacements[key]}")
                seen.add(key)
                continue
        output.append(line)
    if not seen.issuperset(replacements):
        raise ApplyFailure("Could not update managed theme metadata.")
    path.write_text("\n".join(output) + "\n", encoding="utf-8")
    os.chmod(path, 0o644)
    os.chown(path, 0, 0)


def _config_parser(path):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        with path.open(encoding="utf-8") as stream:
            parser.read_file(stream)
    except (OSError, configparser.Error) as error:
        raise ApplyFailure(f"Cannot safely inspect SDDM config {path}: {error}") from error
    return parser


def _ensure_activation_precedence():
    legacy = Path("/etc/sddm.conf")
    if legacy.exists():
        parser = _config_parser(legacy)
        if parser.has_option("Theme", "Current"):
            raise ApplyFailure(
                "/etc/sddm.conf defines Theme.Current and takes precedence over "
                "drop-ins. Remove or change that setting manually, then retry."
            )

    if CONFIG_DIR.exists():
        for path in sorted(CONFIG_DIR.glob("*.conf")):
            if path.name <= CONFIG_NAME or path == CONFIG_TARGET:
                continue
            parser = _config_parser(path)
            if parser.has_option("Theme", "Current"):
                raise ApplyFailure(
                    f"{path} overrides the manager's theme selection. "
                    "Rename or adjust that drop-in, then retry."
                )


def _atomic_write(path, content, mode=0o644):
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, path)
        _set_root_ownership(path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def _remove_path(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        path.unlink(missing_ok=True)
    elif path.exists():
        shutil.rmtree(path)


def _backup_current_state():
    if THEME_TARGET.is_symlink() or CONFIG_TARGET.is_symlink():
        raise ApplyFailure("Refusing to replace a symbolic-link managed target.")
    if THEME_TARGET.exists():
        info = THEME_TARGET.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0:
            raise ApplyFailure("Existing managed theme is not a root-owned directory.")
    if CONFIG_TARGET.exists():
        info = CONFIG_TARGET.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0:
            raise ApplyFailure("Existing managed SDDM config is not a root-owned file.")

    stamp = f"{time.time_ns()}"
    backup = BACKUP_ROOT / stamp
    backup.mkdir(mode=0o700, parents=True)
    had_theme = THEME_TARGET.exists()
    had_config = CONFIG_TARGET.exists()
    state = {"had_theme": had_theme, "had_config": had_config}

    try:
        if had_theme:
            os.replace(THEME_TARGET, backup / "theme")
        if had_config:
            shutil.copy2(CONFIG_TARGET, backup / "sddm.conf")
            os.chmod(backup / "sddm.conf", 0o600)
        (backup / "state.json").write_text(
            json.dumps(state) + "\n", encoding="utf-8"
        )
        os.chmod(backup / "state.json", 0o600)
        return backup, state
    except Exception:
        if had_theme and (backup / "theme").exists() and not THEME_TARGET.exists():
            os.replace(backup / "theme", THEME_TARGET)
        shutil.rmtree(backup, ignore_errors=True)
        raise


def _restore_backup(backup, state):
    _remove_path(THEME_TARGET)
    if state["had_theme"] and (backup / "theme").exists():
        os.replace(backup / "theme", THEME_TARGET)

    if state["had_config"]:
        data = (backup / "sddm.conf").read_text(encoding="utf-8")
        _atomic_write(CONFIG_TARGET, data)
    else:
        CONFIG_TARGET.unlink(missing_ok=True)


def apply(source, settings_json):
    uid = _require_root()
    settings = json.loads(settings_json)
    build_theme_config(settings)
    source_path = _validate_source(source, uid)

    _ensure_real_directory(THEMES_ROOT)
    _ensure_real_directory(CONFIG_DIR)
    _ensure_real_directory(STATE_ROOT, 0o700)
    _ensure_real_directory(BACKUP_ROOT, 0o700)
    _ensure_activation_precedence()

    backup, state = _backup_current_state()
    staging = Path(tempfile.mkdtemp(prefix=f".{THEME_ID}.", dir=THEMES_ROOT))
    try:
        _copy_theme_tree(source_path, staging)
        wallpaper_result = _copy_wallpaper(settings, staging, uid)
        if isinstance(wallpaper_result, tuple):
            effective_settings, wallpaper_name = wallpaper_result
        else:
            effective_settings, wallpaper_name = wallpaper_result, None

        override = serialize_theme_config(effective_settings)
        if wallpaper_name:
            override = override.rstrip() + f"\nbackground={wallpaper_name}\n"
        (staging / "theme.conf.user").write_text(override, encoding="utf-8")
        os.chmod(staging / "theme.conf.user", 0o644)
        _set_root_ownership(staging / "theme.conf.user")
        _write_managed_metadata(staging)

        os.chmod(staging, 0o755)
        _set_root_ownership(staging)
        os.replace(staging, THEME_TARGET)

        _atomic_write(
            CONFIG_TARGET,
            f"[Theme]\nCurrent={THEME_ID}\n",
        )
        return f"Applied {THEME_NAME}. The new theme will be used the next time SDDM starts."
    except Exception:
        _remove_path(staging)
        _restore_backup(backup, state)
        raise


def rollback():
    _require_root()
    if not BACKUP_ROOT.is_dir():
        raise ApplyFailure("There is no saved apply state to restore.")
    backups = sorted(
        (path for path in BACKUP_ROOT.iterdir() if path.is_dir()),
        key=lambda path: path.name,
    )
    if not backups:
        raise ApplyFailure("There is no saved apply state to restore.")

    backup = backups[-1]
    try:
        state = json.loads((backup / "state.json").read_text(encoding="utf-8"))
        if set(state) != {"had_theme", "had_config"}:
            raise ValueError("unexpected backup schema")
        _restore_backup(backup, state)
        shutil.rmtree(backup)
    except (OSError, ValueError, KeyError) as error:
        raise ApplyFailure(f"Could not restore the previous state: {error}") from error
    return "Restored the previous managed theme and SDDM theme selection."


def main(argv=None):
    parser = argparse.ArgumentParser(prog="adwaita-sddm-manager-apply-helper")
    subparsers = parser.add_subparsers(dest="command", required=True)
    apply_parser = subparsers.add_parser("apply")
    apply_parser.add_argument("--source", required=True)
    apply_parser.add_argument("--settings-json", required=True)
    subparsers.add_parser("rollback")
    args = parser.parse_args(argv)

    try:
        if args.command == "apply":
            message = apply(args.source, args.settings_json)
        else:
            message = rollback()
        print(message)
        return 0
    except (ApplyFailure, OSError, ValueError, json.JSONDecodeError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
