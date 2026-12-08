# Adwaita SDDM Manager

A GNOME-native configuration and customization studio for an **already-installed MacTahoe / Tahoe-inspired SDDM theme** on Linux.

> **Project status: early development.** This README is the product and engineering contract. A checkbox or described capability is not a claim that it is implemented or runtime-verified.

## Product direction

This application does **not** create a login theme from scratch and does **not** merely switch between installed themes.

Its purpose is to take the MacTahoe-style SDDM theme already installed on the user's system and **extend its real customization capabilities**. The application provides a polished GTK 4 + Libadwaita control center; the theme's Qt Quick / QML implementation is extended where necessary so that settings in the app produce actual changes in the SDDM greeter.

The existing theme is the visual and functional foundation. Preserve its Tahoe identity, layout, assets, animations, authentication flow, and interaction behavior wherever possible. Add configurability without replacing its design with an unrelated theme.

### Core product principles

- **Extend, don't replace:** build on the user's installed MacTahoe/Tahoe SDDM theme.
- **Preserve the original:** never destructively edit the upstream/system theme in place as the default workflow.
- **Real controls only:** every visible setting must map to a verified QML/configuration capability and visibly affect the greeter.
- **Capability-aware:** inspect the selected theme and expose only settings that can be supported safely.
- **GNOME-native control center:** GTK 4 + Libadwaita for the desktop application; Qt 6 Quick / QML for the greeter.
- **Safe preview:** preview an isolated working copy, never the live greeter.
- **Reversible apply:** back up managed files, validate before activation, and support rollback.
- **No hidden system administration:** do not change the display manager, PAM, accounts, sessions, or unrelated SDDM settings.

## Target platform

| Area | Initial target |
|---|---|
| Distribution | Arch Linux / Arch-based distributions |
| Desktop environment | GNOME 50 |
| Display manager | SDDM |
| Settings application | GTK 4 + Libadwaita |
| Application language | Python 3 + PyGObject |
| Greeter theme | Existing Qt 6 Quick / QML MacTahoe or Tahoe-derived theme |
| Authorization | PolicyKit for narrowly scoped system operations |
| Initial packaging | Arch Linux PKGBUILD |

Compatibility with other distributions, SDDM versions, or Qt versions must be verified before being advertised.

## Intended user workflow

1. **Discover:** detect the installed SDDM theme directory and the currently active theme from the effective SDDM configuration.
2. **Inspect:** read `metadata.desktop`, `theme.conf`, `theme.conf.user`, QML files, and available assets. Build a capability profile based on actual implementation—not assumptions based on a theme's name.
3. **Create a managed derivative:** copy the selected theme into an application-managed theme directory. Preserve the source theme unchanged. Give the derivative its own theme identity/metadata where required.
4. **Customize:** show controls for supported features. Extend QML and configuration handling when a desired feature is not currently exposed by the source theme.
5. **Preview:** render the managed derivative in SDDM test mode from a user-owned temporary copy.
6. **Apply:** after explicit user confirmation and authorization, install/update the managed derivative and configure SDDM to use it.
7. **Restore:** allow the user to switch back to the original theme and restore the previous managed configuration.

The application must clearly distinguish the **original theme**, the **managed working derivative**, and the **currently active theme**.

## Theme development strategy

### Preserve upstream files

Do not directly patch files under `/usr/share/sddm/themes/<upstream-theme>` as the normal development or apply path. Package upgrades may overwrite those changes, and modifying the original makes rollback difficult.

Instead:

- Identify the selected installed theme by its metadata and directory.
- Copy it to a dedicated application-managed theme directory, for example:
  `/usr/share/sddm/themes/adwaita-sddm-manager-tahoe/`.
- Preserve the source theme's QML structure, components, assets, fonts, and behavior.
- Apply deliberate, minimal patches to the managed derivative only.
- Record the source theme ID, source path, source version/hash, and customization schema in application metadata.
- Detect when the upstream source changes and report that the managed derivative may need rebasing. Do not silently overwrite user customizations.
- Keep licensing and attribution notices from the original theme. Verify the source theme's license before copying, modifying, or redistributing it.

The exact managed directory and activation strategy must be finalized after inspecting the installed theme and its license. The original theme must remain available as a fallback.

### QML extension rules

- Understand the existing QML structure before editing it.
- Prefer small, isolated changes and reusable components over replacing `Main.qml`.
- Preserve SDDM's authentication contract, prompts, keyboard behavior, session selection, user model, and power-action handling.
- Use documented SDDM greeter APIs. Do not assume SDDM C++ models expose JavaScript `ListModel` methods such as `.get()`.
- Qualify Qt Quick Controls types when necessary to avoid collisions with SDDM-provided QML types.
- Do not assume a configuration key exists merely because a QML file references `config.someKey`; inspect defaults, fallbacks, and actual use.
- Every new setting needs a default, validation, a documented configuration key, QML behavior, and tests.
- Do not expose arbitrary QML, JavaScript, shell commands, or unrestricted INI keys in the UI.

### Configuration ownership

The application should maintain its own typed settings model and serialize only the keys implemented by the managed theme.

- Inspect both `theme.conf` and `theme.conf.user` in the source theme.
- Preserve existing configuration values and unrelated keys when updating managed overrides.
- Treat theme configuration as theme-specific; do not assume all SDDM themes support the same keys.
- Prefer a theme adapter/profile that describes supported controls, defaults, allowed values, and serialization rules.
- Keep application preferences in:
  `$XDG_CONFIG_HOME/adwaita-sddm-manager/settings.json`.
- Keep generated preview data in a user-owned runtime/cache directory.
- Keep managed theme files and SDDM activation configuration separate from user preferences.

The current installed theme being investigated is `tahoe-sddm-dark`, with its source under `/usr/share/sddm/themes/tahoe-sddm-dark`. This is a development-machine observation, not a hard-coded assumption. The app must discover themes dynamically.

## Initial theme investigation

Before adding controls, inspect the selected theme:

- `metadata.desktop`: theme identity, main QML entry point, configuration file, Qt version, and license/attribution.
- `theme.conf`: shipped defaults.
- `theme.conf.user`: local overrides and existing user configuration.
- `Main.qml` and component QML files: actual visual structure and behavior.
- `config.*` references: configuration values consumed by QML.
- SDDM model usage: users, avatars, sessions, authentication, and power capabilities.
- Assets and fonts: file formats, licensing, and greeter-readable paths.

Produce a capability inventory before implementing the settings UI. Classify each candidate setting as:
1. already configurable through a supported key;
2. present in QML but not exposed through configuration;
3. requiring a small QML extension;
4. unsupported or unsafe to implement.

Only categories 1–3 should become controls, and category 3 requires a deliberate theme patch plus preview/runtime tests.

## Candidate customization areas

These are **investigation targets**, not promises that every MacTahoe theme supports them:

| Area | Possible controls | Required verification |
|---|---|---|
| Background | Wallpaper, fill/fit/center, blur, dim/overlay | Existing background component and image-loading behavior |
| Clock | Visibility, format, size, font, weight, position | Clock component, anchors/layout, configuration access |
| User area | Avatar visibility/size, user-list presentation | SDDM user model, avatar behavior, layout constraints |
| Login form | Field/button appearance, placement, prompt text | Authentication flow and existing QML components |
| Session selector | Visibility, layout, default selection | SDDM session model and session-selection behavior |
| Power actions | Visibility and presentation of sleep/restart/shutdown | SDDM capabilities and existing action components |
| Typography | Supported font family, size, weight | Font availability, licensing, and QML font handling |
| Layout | Carefully bounded spacing and alignment presets | Responsive behavior across resolutions and scaling |

Do not add macOS Lock Screen settings that have no SDDM greeter equivalent, such as screen-saver timers, display-off schedules, FileVault controls, or account security policy.

## Application UX

The desktop application is a standalone GNOME app, not a third-party GNOME Control Center panel.

Use GTK 4 and Libadwaita conventions:

- Navigation sidebar with focused settings pages.
- Clear status for source theme, managed derivative, and active theme.
- Controls grouped by visual area (background, clock, users, login, power).
- Show only capabilities supported by the selected theme profile.
- Mark settings as modified and provide reset-to-theme-defaults behavior.
- Keep preview prominent and separate from Apply.
- Follow GNOME light/dark, accent, and accessibility preferences through Libadwaita.
- Do not force a custom GTK palette or imitate macOS window controls in ways that conflict with GNOME conventions.

The application may use Tahoe-inspired visual styling, but it remains a Libadwaita application.

## Preview architecture

Preview is required and must never alter the live SDDM setup.

1. Copy the managed theme to a private temporary directory owned by the user.
2. Apply the unsaved settings to that temporary copy only.
3. Launch `sddm-greeter-qt6 --test-mode --theme <temporary-theme-path>` when supported by the installed SDDM build.
4. Report QML/runtime errors clearly and keep logs available for diagnosis.
5. Stop the preview process and remove temporary files when preview ends or the app exits.

Verify the exact greeter executable, options, and runtime behavior on the target SDDM package. If test mode is unavailable or unsafe, report the limitation; never fall back to modifying or restarting the live display manager.

## Apply implementation

The Apply action uses a fixed, application-owned helper at
`/usr/bin/adwaita-sddm-manager-apply-helper`, launched through `pkexec`.
It does not invoke a shell or accept arbitrary destination paths.

The helper installs the bundled theme as
`/usr/share/sddm/themes/adwaita-sddm-manager-tahoe`, writes only
`/etc/sddm.conf.d/zzzzzzzz-adwaita-sddm-manager.conf`, and stores the
previous managed theme/configuration under
`/var/lib/adwaita-sddm-manager/backups/`. A custom wallpaper is copied into
the managed theme so the SDDM greeter does not need access to a user's home
directory. The Restore Previous action reverts the last saved apply state.

The helper deliberately refuses to apply when a later SDDM configuration
source (including `/etc/sddm.conf`) overrides `Theme.Current`. Resolve that
conflict explicitly instead of silently editing unrelated configuration.
Applying changes does not restart SDDM. The new theme is selected on the next
SDDM start.

For a system installation, install the project with the theme data files and
console entry point under the system prefix (normally `/usr`). The helper
must be root-owned and not group/world writable; the app refuses to execute a
helper that does not meet those checks. Do not run the GTK application as root.

## Apply, activation, and rollback

Applying changes is a separate, explicit operation.

- The GTK process always runs as the regular user.
- Use a narrow PolicyKit-authorized helper for privileged file operations.
- Validate the managed theme and its metadata before activation.
- Back up the current SDDM theme selection and any files owned by this application.
- Write files atomically and restrict writes to explicit managed paths.
- Preserve all unrelated SDDM configuration, including existing drop-ins.
- Change only the theme selection needed to activate the managed derivative.
- Do not restart SDDM automatically; doing so can terminate the user's graphical session.
- Explain when changes take effect and provide a clear rollback path.
- If apply fails, restore the previous managed state and leave the original theme untouched.

Never provide a generic root shell, arbitrary command runner, or unrestricted file-write API.

## Security and reliability

- Reject path traversal, unsafe symlinks, unsupported file types, and oversized image assets.
- Validate all settings at the application boundary and again in the privileged helper.
- Never interpolate user-controlled data into shell commands.
- Ensure wallpaper and avatar assets are readable by the greeter; copy them into managed locations where appropriate.
- Do not assume a user's home directory is accessible to SDDM.
- Preserve source-theme attribution, license files, and notices.
- Do not bundle or redistribute proprietary Apple assets without permission.
- Log useful diagnostic information without recording passwords or authentication secrets.

## Build a local Arch package

A personal VCS package recipe is provided in `packaging/arch/`. It follows
the Arch Python packaging workflow and builds from the
`feat/safe-apply-managed-theme` branch.

Install the build tools and create/install the package:

```bash
sudo pacman -S --needed base-devel git
cd packaging/arch
makepkg -si
```

The package installs the GTK application, its PolicyKit helper entry point,
the desktop launcher, and the bundled MacTahoe theme data. It does **not**
activate SDDM or change the login screen during package installation. Use
**Apply Changes** in the application when you explicitly want to activate
the managed theme.

The source theme imports Qt Quick and KDE QML modules. The package therefore
depends on `libplasma`, `plasma5support`, and `plasma-workspace` in addition
to Qt 6 modules. This does not switch the desktop session to KDE, but it does
install the runtime QML components needed by this theme.

The application itself does not yet declare a project license in the
repository; the PKGBUILD uses `license=('unknown')` rather than claiming the
theme's license applies to the application code. This recipe is intended for
a personal local build, not AUR submission.

## Development setup

Initial Arch Linux packages (verify package names and runtime modules on the target system):

```bash
sudo pacman -S --needed \
  python python-gobject gtk4 libadwaita \
  sddm qt6-declarative git
```

Create the development environment:

```bash
python -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e .
python -m adwaita_sddm_manager
```

For Fish shell, activate with:

```fish
source .venv/bin/activate.fish
```

Do not run the GTK application as root. UI and QML development should use mock settings and isolated user-owned theme copies. Do not test experimental QML changes against the live greeter.

## Suggested architecture

```text
GTK 4 + Libadwaita application
    |
    +-- Theme discovery and active-theme detection
    |
    +-- Theme inspector
    |     +-- metadata.desktop parser
    |     +-- theme.conf / theme.conf.user parser
    |     +-- QML capability/profile inspection
    |
    +-- Typed settings model
    |     +-- theme-specific adapter
    |     +-- validation and migration
    |
    +-- Managed theme builder
    |     +-- copy source theme
    |     +-- apply minimal QML/config patches
    |     +-- preserve license and provenance
    |
    +-- Preview service
    |     +-- isolated temporary theme copy
    |     +-- SDDM greeter test mode
    |
    +-- Apply / rollback service
          +-- PolicyKit helper
          +-- backup and atomic writes
          +-- managed SDDM theme activation
```

Suggested Python package boundaries:

- `discovery`: locate installed themes and read effective SDDM configuration.
- `inspection`: inspect metadata, INI configuration, QML references, and capabilities.
- `profiles`: theme-specific capability definitions and configuration adapters.
- `settings`: typed, versioned user settings.
- `theme_builder`: create/update a managed derivative without changing the source.
- `preview`: isolated preview lifecycle and diagnostics.
- `apply`: privileged installation, activation, backup, and rollback.
- `ui`: Libadwaita pages and controls.

The current repository may not yet follow these boundaries exactly. Refactor incrementally; do not rewrite working code wholesale without tests.

## Development milestones

### Phase 1 — Correct product foundation
- [x] Python / GTK 4 / Libadwaita application skeleton.
- [x] Main window and initial settings navigation prototype.
- [x] User-side settings persistence and validation prototype.
- [ ] Update application copy and navigation to describe customization of an installed MacTahoe-derived theme.
- [ ] Remove assumptions that the app owns a from-scratch bundled theme.

### Phase 2 — Inspect and identify the source theme
- [ ] Detect installed SDDM themes and current active theme.
- [ ] Correctly resolve SDDM configuration files and drop-in precedence.
- [ ] Inspect theme metadata, license, configuration files, QML structure, and assets.
- [ ] Build a capability inventory for the selected MacTahoe/Tahoe theme.
- [ ] Add tests using representative theme fixtures.

### Phase 3 — Managed derivative and theme adapters
- [ ] Define the application-managed derivative directory and unique theme identity.
- [ ] Copy the source theme without modifying it.
- [ ] Record source provenance and detect upstream changes.
- [ ] Implement a theme-specific adapter for the inspected source theme.
- [ ] Preserve existing configuration and unknown keys when writing managed overrides.
- [ ] Add QML patches incrementally, with focused tests and clear attribution.

### Phase 4 — Real customization controls
- [ ] Implement background controls supported by the source theme.
- [ ] Implement clock controls supported by the source theme.
- [ ] Investigate and implement user/avatar controls.
- [ ] Investigate and implement login/session presentation controls.
- [ ] Investigate and implement power-action controls.
- [ ] Ensure every UI control changes the actual greeter.
- [ ] Hide or disable unsupported settings with an explanation.

### Phase 5 — Isolated preview
- [ ] Preview the managed derivative from a user-owned temporary copy.
- [ ] Apply unsaved values only to the temporary copy.
- [ ] Capture and surface QML/greeter diagnostics.
- [ ] Verify authentication-related UI, keyboard behavior, scaling, and multiple resolutions.
- [ ] Verify preview never writes to system paths or changes active SDDM configuration.

### Phase 6 — Safe apply and recovery
- [ ] Add the narrow PolicyKit helper.
- [ ] Install/update only the application-managed derivative.
- [ ] Back up active theme selection and managed files.
- [ ] Activate the derivative without overwriting unrelated SDDM settings.
- [ ] Add rollback to the original theme and previous managed state.
- [ ] Test failed writes, interrupted operations, and package upgrades.

### Phase 7 — Packaging and release
- [ ] Create and test an Arch PKGBUILD.
- [ ] Add desktop entry, application icon, and AppStream metadata.
- [ ] Declare and verify runtime dependencies.
- [ ] Test install, upgrade, uninstall, and rollback.
- [ ] Document supported theme source versions, SDDM versions, and Qt versions.

## Testing requirements

- [ ] App launches as an unprivileged user.
- [ ] Theme discovery handles missing, malformed, and unreadable theme directories.
- [ ] Active-theme detection respects SDDM configuration precedence.
- [ ] Capability detection does not expose unsupported settings.
- [ ] Source theme remains byte-for-byte unchanged by preview and apply.
- [ ] Managed derivative preserves required assets and license notices.
- [ ] Configuration updates preserve unrelated keys.
- [ ] QML loads without runtime errors on the target SDDM/Qt packages.
- [ ] Authentication prompts and keyboard interaction remain functional.
- [ ] User/session models are handled using the correct SDDM APIs.
- [ ] Preview leaves no orphan process and changes no production files.
- [ ] Apply touches only application-managed paths and intended theme selection.
- [ ] Rollback restores the previous active theme and managed files.
- [ ] No automatic SDDM restart occurs.

## References

- [SDDM](https://github.com/sddm/sddm)
- [SDDM documentation](https://github.com/sddm/sddm/wiki)
- [ArchWiki: SDDM](https://wiki.archlinux.org/title/SDDM)
- [Qt Quick](https://doc.qt.io/qt-6/qtquick-index.html)
- [Qt Quick Controls](https://doc.qt.io/qt-6/qtquickcontrols-index.html)
- [GNOME Libadwaita](https://gnome.pages.gitlab.gnome.org/libadwaita/)
- [GTK 4](https://docs.gtk.org/gtk4/)
- [PyGObject](https://pygobject.gnome.org/)
- [PolicyKit](https://www.freedesktop.org/software/polkit/docs/latest/)

## Naming and attribution

- Application: **Adwaita SDDM Manager**
- Theme foundation: **the user's installed MacTahoe / Tahoe-inspired SDDM theme**
- The application is an independent Linux project and is not affiliated with or endorsed by Apple.
- Preserve the original theme author's attribution and license.
- Do not redistribute Apple-owned wallpapers, icons, fonts, or other proprietary assets unless their licenses explicitly permit it.

## License

The application license and the source theme's license are separate matters. Choose a license for original application code, and preserve the selected theme's original license and notices in any managed derivative. Verify that modification and redistribution are permitted before publishing binaries or source bundles.
