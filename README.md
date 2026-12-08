# Adwaita SDDM Manager

A GNOME-native settings application for configuring a macOS Tahoe-inspired SDDM login screen on Arch Linux.

> **Project status: Specification / early development.** This README defines the product scope and implementation plan. Features described here are targets, not claims that the application is already implemented.

## Overview

Adwaita SDDM Manager provides a focused, visual settings experience inspired by the relevant parts of macOS System Settings. It configures one bundled SDDM theme, **Adwaita Tahoe**, so users do not need to edit SDDM configuration files or QML by hand.

The project deliberately does **not** aim to be a general-purpose SDDM configuration editor. It exposes only user-facing login-screen controls that have a clear macOS analogue and that the bundled theme can implement reliably.

### Product principles

- **Simple:** no raw SDDM, Qt, QML, or INI configuration screens.
- **Visual:** wallpaper and login-screen preview are central to the experience.
- **GNOME-native:** GTK 4 and Libadwaita, with GNOME conventions and accessibility.
- **Standalone integration:** ships as a normal Settings-category desktop application with its own Libadwaita sidebar. It does not claim to be a third-party GNOME Control Center panel; upstream GNOME Control Center does not provide a stable general-purpose plugin API for arbitrary external panels.
- **Safe:** the desktop application runs unprivileged; a narrowly scoped privileged helper applies system changes.
- **Honest controls:** never show a setting that the active bundled theme or SDDM backend cannot actually honor.
- **Reversible:** back up files before applying changes and provide restore defaults / rollback.

## Target platform

| Area | Target |
|---|---|
| Distribution | Arch Linux (initial target) |
| Desktop environment | GNOME 50 |
| Display manager | SDDM |
| Settings application | GTK 4 + Libadwaita |
| Application language | Python 3 + PyGObject |
| SDDM theme | Qt 6 Quick / QML |
| Authorization | PolicyKit |
| Initial packaging | Arch Linux PKGBUILD |

Other distributions and GNOME versions may be supported later, but are not part of the initial compatibility promise.

## Scope

### Included settings

The UI follows the macOS-style grouping and vocabulary, while only exposing controls that can be implemented by the bundled SDDM theme.

| App page | Setting | Implementation |
|---|---|---|
| **Lock Screen** | Background image | Select a local image and preview it |
| **Lock Screen** | Wallpaper display mode | Fill / fit / center, implemented by the theme |
| **Lock Screen** | Large clock | Show or hide the clock |
| **Lock Screen** | Clock position | Supported preset positions, not arbitrary coordinates |
| **Lock Screen** | Clock font and weight | Choose from installed fonts and supported weights |
| **Lock Screen** | Clock size | Bounded size control |
| **Lock Screen** | Lock-screen message | Optional user-defined message |
| **User Picture** | Login avatar | Select an image for the selected local user, where supported by SDDM's user model |
| **Login Options** | Login presentation | User list or username/password form |
| **Login Options** | Password hint | Not included unless a secure, real backend implementation exists; SDDM does not provide macOS password-hint behavior by default |
| **Power Options** | Sleep / Restart / Shut Down visibility | Show or hide the corresponding theme actions when the greeter and system support them |

### macOS concepts intentionally not reproduced

Some macOS Lock Screen options do not map to a login greeter:

- Screen-saver start timers.
- Display-off timers for battery or power adapter.
- macOS-specific “require password after screen saver” timing.
- macOS account and FileVault controls.

These belong to the running desktop, power-management stack, or macOS account system—not to SDDM's login theme. They will not be presented as SDDM settings.

### Out of scope

- General SDDM administration or arbitrary configuration editing.
- Theme marketplace / third-party theme manager.
- Editing arbitrary QML or theme configuration keys.
- Changing the active display manager.
- Changing desktop sessions, keyboard layouts, monitor layout, or system-wide power policy.
- Managing passwords, PAM, authentication policy, or user accounts.
- Applying macOS artwork, fonts, icons, or other proprietary assets without permission.

## UX and visual design

### Design direction: macOS Tahoe Glass

The application should evoke the visual language of macOS Tahoe while remaining a genuine GNOME application. The first implementation is a standalone native app with an in-app navigation sidebar, discoverable from GNOME's application search. It is not a GNOME Shell extension and does not patch GNOME Control Center.

The application should:

- Libadwaita navigation and interaction patterns.
- A compact sidebar or Adw.NavigationSplitView-style layout.
- Rounded preview surfaces and restrained translucent/glass-inspired layers.
- Light and dark appearance following the GNOME system preference.
- System accent color and high-contrast preference through Libadwaita.
- No hard-coded light/dark palettes or forced application theme.
- Clear typography, spacing, and keyboard navigation.
- No imitation of macOS window controls that conflicts with GNOME conventions.
- No custom CSS that makes controls inaccessible or unreadable.

The **login screen theme** may use a stronger Tahoe-inspired visual treatment (blur-like panels, translucent surfaces, large clock, and wallpaper composition). The settings app itself remains GTK 4 / Libadwaita.

**Theme-following behavior:** the app follows GNOME's light/dark preference, system accent color, and high-contrast mode using standard Libadwaita widgets and style APIs. It does not promise to reproduce arbitrary third-party GTK theme CSS: Libadwaita intentionally provides its own consistent widget styling. The app must not force a custom dark/light palette or hard-code accent colors.

### Navigation

1. **Lock Screen** — wallpaper, clock, and message.
2. **User Picture** — login avatar.
3. **Login Options** — user-list or username/password presentation.
4. **Power Options** — visibility of supported power actions.

The main page includes a prominent preview and an **Apply Changes** action. Unsaved changes must be clearly indicated. **Preview** must never modify the installed production theme or active SDDM configuration.

## Live preview

Live preview is a required product feature.

### Expected flow

1. The user changes one or more settings in the GTK application.
2. The application writes a temporary, validated preview configuration in a user-owned runtime/cache directory.
3. The preview service launches the bundled QML theme using SDDM's greeter test mode, if supported by the installed SDDM version.
4. The preview appears in a separate window/process; it must not replace or restart the active display manager.
5. The user can return to the settings app and continue editing, or close the preview.
6. **Apply Changes** is a separate action that installs the theme/configuration system-wide after authorization.

The exact test-mode command-line options and behavior must be verified against the installed SDDM version during implementation. If a particular SDDM build cannot safely render the test theme, the application must report that limitation and offer a non-interactive static preview rather than silently falling back to modifying the live greeter.

### Preview isolation requirements

- Preview data must be separate from production data.
- Preview must not write to `/etc`, `/usr/share/sddm`, or other system locations.
- Preview must not restart, stop, or replace SDDM.
- Preview processes must be terminated when the preview window closes.
- User-provided paths and text must be validated before being passed to QML.

## Architecture

The project has two distinct UI technologies because SDDM themes use Qt Quick while the settings application is a GNOME application.

```text
┌──────────────────────────────────────────────┐
│ GTK 4 + Libadwaita application                │
│ Pages · controls · wallpaper picker · preview│
└──────────────────────┬───────────────────────┘
                       │ typed settings model
             ┌─────────┴──────────┐
             │                    │
      Preview service       Apply service
      user session          PolicyKit request
             │                    │
      temporary theme       privileged helper
      configuration               │
             │             validated file operations
      SDDM greeter test            │
      mode (isolated)       /usr/share/sddm/themes/
                             /etc/sddm.conf.d/
                                    │
                             SDDM greeter
                                    │
                         Adwaita Tahoe QML theme
```

### Components

| Component | Responsibility |
|---|---|
| GTK application | User interface, settings state, validation, preview controls |
| Settings model | Typed, versioned representation of supported options |
| Theme package | Bundled QML theme and its assets |
| Theme configuration writer | Converts validated settings to the theme's supported configuration format |
| Preview service | Creates isolated preview data and starts/stops test-mode greeter |
| Privileged helper | Performs a small allowlist of privileged filesystem operations |
| PolicyKit | Requests administrator authorization for system changes |
| Backup/restore service | Saves previous managed files and restores them when requested |

### Configuration ownership

Use a versioned application settings model as the source of truth. Do not expose arbitrary SDDM keys in the UI.

Suggested user-side settings file:

```text
$XDG_CONFIG_HOME/adwaita-sddm-manager/settings.json
```

Suggested managed system paths (final paths must be confirmed in the PKGBUILD):

```text
/usr/share/sddm/themes/adwaita-tahoe/
/etc/sddm.conf.d/90-adwaita-sddm-manager.conf
```

The application should configure SDDM to use the bundled theme through a dedicated, clearly named drop-in. It must preserve unrelated SDDM configuration and must not overwrite files it does not own.

The theme's user-facing values should be passed using the SDDM theme configuration mechanism (for example, a managed theme configuration override where supported by the installed SDDM version). Confirm the exact precedence and behavior against SDDM documentation and the target package before implementation.

### Example settings model

This is an application-owned JSON model, not an SDDM configuration file:

```json
{
  "schema_version": 1,
  "lock_screen": {
    "wallpaper": "",
    "wallpaper_mode": "fill",
    "clock_enabled": true,
    "clock_position": "center",
    "clock_font": "system-ui",
    "clock_weight": "light",
    "clock_size": 92,
    "message_enabled": false,
    "message": ""
  },
  "user_picture": {
    "enabled": true
  },
  "login_options": {
    "presentation": "user-list"
  },
  "power_options": {
    "sleep": true,
    "restart": true,
    "shutdown": true
  }
}
```

Implementation requirements:

- Validate the schema version and migrate older settings when needed.
- Use enums/allowlists for modes, positions, and font weights.
- Bound numeric values such as clock size.
- Treat all user-provided strings as untrusted input.
- Do not allow arbitrary QML expressions, shell commands, or configuration keys.

## Theme implementation

The bundled theme is named **Adwaita Tahoe** and is implemented in Qt Quick / QML.

Expected QML building blocks:

```text
theme/adwaita-tahoe/
├── Main.qml
├── components/
│   ├── Clock.qml
│   ├── LoginForm.qml
│   ├── UserList.qml
│   ├── UserAvatar.qml
│   ├── Message.qml
│   └── PowerActions.qml
├── theme.conf
└── assets/
```

The theme must implement the actual SDDM greeter contract, including authentication prompts, keyboard interaction, session handling where applicable, and power actions exposed by SDDM. A visual mockup alone is not a functioning login theme.

QML must read only documented SDDM greeter APIs and the explicitly supported theme configuration keys. The theme must not assume that every user, avatar, power action, or font exists.

## Security and reliability

Security is a core requirement because applying a theme modifies system-owned files.

- The GTK application must never run as root.
- Use PolicyKit for privileged operations.
- The helper must expose narrow, explicit operations—not a generic root shell or arbitrary command runner.
- The helper must accept structured data and validate every field independently.
- Never interpolate user-provided strings into shell commands.
- Restrict writes to the application's managed directories and files.
- Reject path traversal, symlinks escaping managed directories, unsupported file types, and oversized images.
- Copy selected wallpaper/avatar assets into a managed location; do not depend on a user's home directory being readable by the greeter.
- Write files atomically (temporary file, fsync where appropriate, then rename).
- Back up managed files before applying changes.
- Preserve unrelated SDDM configuration and existing user data.
- Provide rollback if installation or validation fails.
- Do not restart SDDM automatically. Restarting a display manager can terminate the current graphical session.
- Explain that applied changes are intended for the next greeter start/login cycle; clearly communicate when a restart would be required.

## Dependencies

Initial Arch Linux development dependencies (package names should be verified against the current Arch repositories when packaging):

```bash
sudo pacman -S --needed \
  python python-gobject gtk4 libadwaita \
  sddm qt6-declarative git
```

Additional runtime dependencies may include the Qt Quick modules required by the bundled theme and PolicyKit integration. The final package must declare all required runtime dependencies explicitly.

## Development setup

The initial project uses Python 3, PyGObject, GTK 4, and Libadwaita.

Suggested development commands once the Python package skeleton exists:

```bash
# Install GTK / Python GI bindings from Arch packages first
sudo pacman -S --needed python python-gobject gtk4 libadwaita

python -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e .
python -m adwaita_sddm_manager
```

Do not use the development command to apply system changes. During UI development, use mock settings and user-owned preview data.

## Suggested repository layout

```text
.
├── README.md
├── LICENSE
├── pyproject.toml
├── data/
│   ├── io.github.adwaita_sddm_manager.desktop
│   ├── io.github.adwaita_sddm_manager.metainfo.xml
│   └── icons/
├── src/
│   └── adwaita_sddm_manager/
│       ├── __init__.py
│       ├── main.py
│       ├── application.py
│       ├── ui/
│       │   ├── window.py
│       │   ├── lock_screen.py
│       │   ├── wallpaper.py
│       │   ├── user_picture.py
│       │   ├── login_options.py
│       │   ├── power_options.py
│       │   └── preview.py
│       ├── services/
│       │   ├── settings.py
│       │   ├── sddm.py
│       │   ├── theme_config.py
│       │   ├── wallpaper.py
│       │   ├── preview.py
│       │   ├── backup.py
│       │   └── authorization.py
│       └── models/
│           └── settings.py
├── privileged/
│   ├── helper.py
│   └── io.github.adwaita_sddm_manager.policy
├── theme/
│   └── adwaita-tahoe/
│       ├── Main.qml
│       ├── components/
│       ├── theme.conf
│       └── assets/
├── packaging/
│   └── arch/
│       └── PKGBUILD
└── tests/
    ├── test_settings.py
    ├── test_theme_config.py
    └── test_paths.py
```

## Development milestones

### Phase 1 — UI foundation
- [x] Create Python application skeleton.
- [x] Build the Libadwaita main window and navigation.
- [x] Add Lock Screen, User Picture, Login Options, and Power Options prototype pages.
- [x] Add a user-owned JSON settings store for the prototype controls.
- [x] Add wallpaper file selection and clear action.
- [x] Add a bounded clock-size control.\n- [x] Add an Apply Changes UI entry point with an explicit not-yet-available notice (no system writes).
- [x] Follow GNOME light/dark, accent-color, and high-contrast preferences using Libadwaita defaults.
- [ ] Establish final Tahoe-inspired visual polish while preserving GNOME accessibility.

The UI foundation includes local wallpaper selection, an in-app image preview, and clock-size persistence. A pure-Python settings contract validates values before they reach preview/apply services. The Adwaita Tahoe QML theme now implements wallpaper display modes, configurable clock placement and typography, optional welcome text, user selection with avatar visibility, session selection, and capability-checked power actions. It uses SDDM's model roles inside delegates rather than assuming its C++ list models expose JavaScript ListModel methods. Runtime validation of all these paths on the target Arch packages remains pending. The theme configuration writer emits an allowlisted `theme.conf.user` override atomically. The isolated preview service copies the theme into a private temporary directory, writes the override there, and launches `sddm-greeter-qt6 --test-mode --theme PATH`. The UI now exposes Preview / Stop Preview and cleans up the process when the application closes. The preview path does not install the theme, modify system SDDM configuration, or restart SDDM. Actual rendering still needs verification on the target Arch system.

### Phase 2 — Bundled SDDM theme
- [x] Define a versioned, validated Python settings contract shared by future UI, preview, and apply services.
- [x] Add unit tests for defaults, legacy UI settings, enum allowlists, type checks, and bounds.
- [x] Add writer tests for allowlisted keys, atomic output, file permissions, and rejection of system paths.
- [x] Add the initial Qt 6 / QML theme bundle (`Main.qml`, `metadata.desktop`, and `theme.conf`).
- [x] Implement wallpaper loading and Fill/Fit/Center display modes (runtime edge-case validation pending).
- [x] Implement top/center/bottom clock placement, font family, weight, and size.
- [x] Implement optional welcome message display.
- [x] Implement user selection and conditional avatar display using SDDM model roles.
- [x] Wire supported sleep, restart, and shutdown actions with capability checks.
- [ ] Verify authentication, keyboard navigation, avatar loading, and all layouts with SDDM on target Arch packages.

### Phase 3 — Backend and safe apply
- [x] Implement validated, deterministic `theme.conf.user` generation for user-owned preview directories.
- [ ] Implement wallpaper/avatar asset installation.
- [ ] Add PolicyKit helper with a strict operation allowlist.
- [ ] Add backup, atomic writes, validation, and rollback.
- [ ] Preserve unrelated SDDM settings.

### Phase 4 — Live preview
- [x] Verify the SDDM greeter CLI contract: `--test-mode` and `--theme PATH` (runtime verification on Arch remains pending).
- [x] Implement isolated temporary preview configuration and a private copy of the bundled theme.
- [x] Launch and manage the Qt 6 greeter process; stop it when the preview is closed or the app exits.
- [x] Keep preview writes inside a private temporary directory; reject symlinks in the bundled theme.
- [x] Report a clear error when `sddm-greeter-qt6` is unavailable.
- [ ] Verify the preview visually and validate QML runtime behavior on target Arch packages.

### Phase 5 — Packaging and release
- [ ] Create and test an Arch PKGBUILD.
- [ ] Add desktop entry, application icon, and AppStream metadata.
- [ ] Declare runtime dependencies.
- [ ] Test install, upgrade, uninstall, and rollback.
- [ ] Document supported SDDM and GNOME versions.

## Testing checklist

- [ ] Application launches as a regular user.
- [ ] Settings persist and reload correctly.
- [ ] Invalid values and paths are rejected.
- [ ] Wallpaper files are copied to a greeter-readable location.
- [ ] Preview does not alter live SDDM configuration.
- [ ] Preview closes cleanly and leaves no orphan process.
- [ ] Apply requests authorization only when needed.
- [ ] Apply changes only files owned by this application.
- [ ] Existing unrelated SDDM configuration is preserved.
- [ ] Failed apply restores the previous managed state.
- [ ] The greeter remains usable with keyboard-only navigation.
- [ ] Authentication, session selection, and power actions work.
- [ ] No automatic display-manager restart occurs.

## Design and implementation references

- [SDDM project](https://github.com/sddm/sddm)
- [SDDM documentation](https://github.com/sddm/sddm/wiki)
- [ArchWiki: SDDM](https://wiki.archlinux.org/title/SDDM)
- [GNOME Libadwaita documentation](https://gnome.pages.gitlab.gnome.org/libadwaita/)
- [GTK documentation](https://docs.gtk.org/gtk4/)
- [PyGObject documentation](https://pygobject.gnome.org/)
- [Qt Quick documentation](https://doc.qt.io/qt-6/qtquick-index.html)
- [PolicyKit documentation](https://www.freedesktop.org/software/polkit/docs/latest/)

## Naming and branding

- Application: **Adwaita SDDM Manager**
- Bundled theme: **Adwaita Tahoe**
- Design inspiration: macOS Tahoe
- This is an independent Linux project and is not affiliated with or endorsed by Apple.
- Do not redistribute Apple-owned wallpapers, icons, fonts, or other proprietary assets unless their licenses explicitly permit it.

## License

License: **TBD**. Choose and add a license before publishing or distributing releases. Ensure the application code, QML theme, icons, fonts, and bundled assets each have compatible licenses.
