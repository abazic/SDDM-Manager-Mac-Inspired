"""Libadwaita main window and settings pages.

The UI deliberately uses standard GTK/Libadwaita widgets and system style
preferences. Avoid hard-coded colors or app-specific light/dark styles.
"""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk

from .settings import SettingsStore
from .preview import start_preview
from .apply_service import ApplyError, apply_theme, rollback_theme


class MainWindow(Adw.ApplicationWindow):
    PAGES = [
        ("lock-screen", "Lock Screen", "preferences-desktop-wallpaper-symbolic"),
        ("user-picture", "User Picture", "avatar-default-symbolic"),
        ("power-options", "Power Options", "system-shutdown-symbolic"),
    ]
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("Adwaita SDDM Manager")
        self.set_default_size(980, 700)
        self.settings = SettingsStore()
        self.preview_session = None
        self.connect("close-request", self._on_close_request)

        split = Adw.NavigationSplitView()
        split.set_min_sidebar_width(210)
        split.set_max_sidebar_width(280)
        split.set_sidebar_width_fraction(0.25)
        split.set_sidebar(self._build_sidebar())
        split.set_content(self._build_content())
        self.set_content(split)
        self.nav_list.select_row(self.nav_list.get_row_at_index(0))

    def _build_sidebar(self):
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar.set_margin_top(12)
        sidebar.set_margin_bottom(18)
        sidebar.set_margin_start(10)
        sidebar.set_margin_end(10)

        heading = Adw.HeaderBar()
        heading.set_show_end_title_buttons(False)
        heading.set_title_widget(
            Gtk.Label(label="SDDM Manager", css_classes=["title"])
        )
        sidebar.append(heading)

        self.nav_list = Gtk.ListBox()
        self.nav_list.add_css_class("navigation-sidebar")
        self.nav_list.set_selection_mode(Gtk.SelectionMode.SINGLE)

        for page_id, title, icon_name in self.PAGES:
            row = Gtk.ListBoxRow()
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            box.set_margin_top(9)
            box.set_margin_bottom(9)
            box.set_margin_start(10)
            box.set_margin_end(10)
            box.append(Gtk.Image.new_from_icon_name(icon_name))
            box.append(Gtk.Label(label=title, xalign=0, hexpand=True))
            row.set_child(box)
            row.page_id = page_id
            row.page_title = title
            self.nav_list.append(row)

        self.nav_list.connect("row-selected", self._on_page_selected)
        sidebar.append(self.nav_list)

        note = Gtk.Label(
            label="Customize the MacTahoe login screen.",
            wrap=True,
            xalign=0,
        )
        note.add_css_class("dim-label")
        note.set_margin_start(8)
        note.set_margin_end(8)
        sidebar.append(note)

        return Adw.NavigationPage.new(sidebar, "Settings")

    def _build_content(self):
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        self.page_title = Gtk.Label(label="Lock Screen", css_classes=["title"])
        header.set_title_widget(self.page_title)
        toolbar.add_top_bar(header)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_vexpand(True)
        self.stack.add_named(self._lock_screen_page(), "lock-screen")
        self.stack.add_named(self._user_picture_page(), "user-picture")
        self.stack.add_named(self._power_options_page(), "power-options")

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_child(self.stack)
        toolbar.set_content(scroller)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        footer.set_margin_top(8)
        footer.set_margin_bottom(12)
        footer.set_margin_start(20)
        footer.set_margin_end(20)
        footer.append(Gtk.Image.new_from_icon_name("preferences-desktop-theme-symbolic"))
        appearance_note = Gtk.Label(label="Appearance follows your GNOME preferences")
        appearance_note.add_css_class("dim-label")
        footer.append(appearance_note)
        footer.append(Gtk.Box(hexpand=True))

        self.preview_button = Gtk.Button(label="Preview")
        self.preview_button.set_valign(Gtk.Align.CENTER)
        self.preview_button.connect("clicked", self._on_preview_clicked)
        footer.append(self.preview_button)

        self.restore_button = Gtk.Button(label="Restore Previous")
        self.restore_button.set_valign(Gtk.Align.CENTER)
        self.restore_button.connect("clicked", self._on_restore_clicked)
        footer.append(self.restore_button)

        self.apply_button = Gtk.Button(label="Apply Changes")
        self.apply_button.add_css_class("suggested-action")
        self.apply_button.set_valign(Gtk.Align.CENTER)
        self.apply_button.connect("clicked", self._on_apply_clicked)
        footer.append(self.apply_button)

        toolbar.add_bottom_bar(footer)

        return Adw.NavigationPage.new(toolbar, "Adwaita SDDM Manager")

    def _on_preview_clicked(self, _button):
        if self.preview_session is not None:
            was_running = self.preview_session.is_running
            self.preview_session.close()
            self.preview_session = None
            self.preview_button.set_label("Preview")
            if was_running:
                return

        try:
            self.preview_session = start_preview(self.settings.data)
        except (OSError, ValueError) as error:
            dialog = Adw.MessageDialog.new(
                self,
                "Preview could not be started",
                str(error),
            )
            dialog.add_response("close", "Close")
            dialog.set_default_response("close")
            dialog.present()
            return

        self.preview_button.set_label("Stop Preview")

    def _on_close_request(self, *_args):
        if self.preview_session is not None:
            self.preview_session.close()
            self.preview_session = None
        return False

    def _show_operation_result(self, title, message, error=False):
        dialog = Adw.MessageDialog.new(self, title, message)
        dialog.add_response("close", "Close")
        dialog.set_default_response("close")
        dialog.set_close_response("close")
        if error:
            dialog.set_response_appearance("close", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.present()

    def _on_apply_clicked(self, _button):
        dialog = Adw.MessageDialog.new(
            self,
            "Apply MacTahoe changes?",
            "This installs an application-managed copy of the theme and makes "
            "it the SDDM theme. The original theme and unrelated SDDM settings "
            "are left untouched. Administrator authorization is required. "
            "The login manager will not be restarted; the change takes effect "
            "the next time SDDM starts.",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("apply", "Apply")
        dialog.set_response_appearance("apply", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("apply")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._on_apply_confirmed)
        dialog.present()

    def _on_apply_confirmed(self, dialog, response):
        dialog.close()
        if response != "apply":
            return
        self.apply_button.set_sensitive(False)
        try:
            message = apply_theme(self.settings.data)
        except (ApplyError, OSError, ValueError) as error:
            self._show_operation_result("Could not apply theme", str(error), error=True)
        else:
            self._show_operation_result("Theme applied", message)
        self.apply_button.set_sensitive(True)

    def _on_restore_clicked(self, _button):
        dialog = Adw.MessageDialog.new(
            self,
            "Restore previous SDDM theme?",
            "This restores the theme and theme selection saved before the "
            "last successful Apply operation.",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("restore", "Restore")
        dialog.set_response_appearance("restore", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("restore")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._on_restore_confirmed)
        dialog.present()

    def _on_restore_confirmed(self, dialog, response):
        dialog.close()
        if response != "restore":
            return
        self.restore_button.set_sensitive(False)
        try:
            message = rollback_theme()
        except (ApplyError, OSError, ValueError) as error:
            self._show_operation_result("Could not restore previous theme", str(error), error=True)
        else:
            self._show_operation_result("Previous theme restored", message)
        self.restore_button.set_sensitive(True)
    def _page(self, title, description):
        page = Adw.PreferencesPage()
        page.set_title(title)
        page.set_description(description)
        page.set_margin_top(18)
        page.set_margin_bottom(24)
        page.set_margin_start(24)
        page.set_margin_end(24)
        return page

    def _group(self, page, title, description=None):
        group = Adw.PreferencesGroup()
        group.set_title(title)
        if description:
            group.set_description(description)
        page.add(group)
        return group

    def _switch_row(self, group, title, subtitle, section, key):
        row = Adw.SwitchRow()
        row.set_title(title)
        row.set_subtitle(subtitle)
        row.set_active(bool(self.settings.get(section, key)))
        row.connect(
            "notify::active",
            lambda widget, *_: self.settings.set(section, key, widget.get_active()),
        )
        group.add(row)
        return row

    def _combo_row(self, group, title, subtitle, section, key, options):
        row = Adw.ComboRow()
        row.set_title(title)
        row.set_subtitle(subtitle)
        row.set_model(Gtk.StringList.new(options))
        current = self.settings.get(section, key)
        row.set_selected(options.index(current) if current in options else 0)
        row.connect(
            "notify::selected",
            lambda widget, *_: self.settings.set(
                section, key, options[widget.get_selected()]
            ),
        )
        group.add(row)
        return row

    def _wallpaper_preview(self, group):
        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        container.set_margin_top(8)
        container.set_margin_bottom(8)

        self.wallpaper_picture = Gtk.Picture()
        self.wallpaper_picture.set_size_request(420, 220)
        self.wallpaper_picture.set_can_shrink(True)
        self.wallpaper_picture.set_content_fit(Gtk.ContentFit.COVER)
        self.wallpaper_picture.add_css_class("card")

        self.wallpaper_placeholder = Gtk.Image.new_from_icon_name(
            "image-x-generic-symbolic"
        )
        self.wallpaper_placeholder.set_pixel_size(48)
        self.wallpaper_placeholder.add_css_class("dim-label")

        overlay = Gtk.Overlay()
        overlay.set_child(self.wallpaper_picture)
        overlay.add_overlay(self.wallpaper_placeholder)
        overlay.set_size_request(420, 220)
        container.append(overlay)

        hint = Gtk.Label(label="Preview of the selected login background")
        hint.add_css_class("dim-label")
        hint.set_xalign(0)
        container.append(hint)

        group.add(container)
        self._refresh_wallpaper_preview()

    def _refresh_wallpaper_preview(self):
        path = self.settings.get("lock_screen", "wallpaper")
        if path:
            from gi.repository import Gio
            wallpaper_file = Gio.File.new_for_path(path)
            if wallpaper_file.query_exists(None):
                self.wallpaper_picture.set_file(wallpaper_file)
                self.wallpaper_placeholder.set_visible(False)
                return

        self.wallpaper_picture.set_file(None)
        self.wallpaper_placeholder.set_visible(True)

    def _wallpaper_row(self, group):
        row = Adw.ActionRow()
        row.set_title("Background image")
        row.set_subtitle(self._wallpaper_description())
        row.set_activatable(False)

        choose_button = Gtk.Button(label="Choose…")
        choose_button.add_css_class("flat")
        choose_button.set_valign(Gtk.Align.CENTER)
        choose_button.connect("clicked", self._choose_wallpaper)
        row.add_suffix(choose_button)

        clear_button = Gtk.Button.new_from_icon_name("edit-clear-symbolic")
        clear_button.add_css_class("flat")
        clear_button.set_valign(Gtk.Align.CENTER)
        clear_button.set_tooltip_text("Clear selected image")
        clear_button.connect("clicked", self._clear_wallpaper)
        row.add_suffix(clear_button)

        group.add(row)
        self.wallpaper_row = row

    def _wallpaper_description(self):
        path = self.settings.get("lock_screen", "wallpaper")
        return path if path else "No image selected"

    def _choose_wallpaper(self, _button):
        chooser = Gtk.FileChooserNative.new(
            "Choose a login screen background",
            self,
            Gtk.FileChooserAction.OPEN,
            "Select",
            "Cancel",
        )
        image_filter = Gtk.FileFilter()
        image_filter.set_name("Images")
        for mime_type in (
            "image/png",
            "image/jpeg",
            "image/webp",
            "image/bmp",
        ):
            image_filter.add_mime_type(mime_type)
        chooser.add_filter(image_filter)
        chooser.connect("response", self._on_wallpaper_chosen)
        chooser.show()

    def _on_wallpaper_chosen(self, chooser, response):
        if response == Gtk.ResponseType.ACCEPT:
            selected = chooser.get_file()
            if selected is not None and selected.get_path():
                self.settings.set("lock_screen", "wallpaper", selected.get_path())
                self.wallpaper_row.set_subtitle(self._wallpaper_description())
                self._refresh_wallpaper_preview()
        chooser.destroy()

    def _clear_wallpaper(self, _button):
        self.settings.set("lock_screen", "wallpaper", "")
        self.wallpaper_row.set_subtitle(self._wallpaper_description())
        self._refresh_wallpaper_preview()

    def _lock_screen_page(self):
            page = self._page(
                "Lock Screen",
                "Customize the MacTahoe login screen appearance.",
            )

            appearance = self._group(
                page,
                "Background",
                "Choose a custom image or keep the bundled MacTahoe wallpaper.",
            )
            self._wallpaper_preview(appearance)
            self._wallpaper_row(appearance)

            self._switch_row(
                appearance,
                "Show clock",
                "Display the clock on the login screen.",
                "lock_screen",
                "clock_enabled",
            )

            clock = self._group(
                page,
                "Clock",
                "Adjust the size and shape of the clock digits.",
            )

            row = Adw.ActionRow()
            row.set_title("Clock size")
            row.set_subtitle("Font size in points")

            adjustment = Gtk.Adjustment.new(
                float(self.settings.get("lock_screen", "clock_size")),
                48.0,
                160.0,
                1.0,
                8.0,
                0.0,
            )
            spin = Gtk.SpinButton.new(adjustment, 1.0, 0)
            spin.set_valign(Gtk.Align.CENTER)
            spin.connect(
                "value-changed",
                lambda widget: self.settings.set(
                    "lock_screen",
                    "clock_size",
                    widget.get_value_as_int(),
                ),
            )
            row.add_suffix(spin)
            clock.add(row)

            style_row = Adw.ComboRow()
            style_row.set_title("Digit style")
            style_row.set_subtitle("Font: original. Stretched: original shapes, vertical parts lengthened. Tall: drawn digits")
            style_values = ["font", "stretched", "tall"]
            style_row.set_model(Gtk.StringList.new(["Font (original)", "Font, lengthened", "Tall (drawn)"]))
            current = self.settings.get("lock_screen", "clock_style")
            style_row.set_selected(style_values.index(current) if current in style_values else 0)
            clock.add(style_row)

            shape_rows = []
            for key, title, subtitle, minimum, maximum in (
                ("clock_stretch", "Digit height",
                 "Percent of clock size; Lengthened never goes below its shortest shape", 90, 400),
                ("clock_thickness", "Digit thickness",
                 "Percent of clock size; above 17 only vertical strokes widen", 8, 24),
            ):
                shape_rows.append(
                    self._spin_row(clock, title, subtitle, key, minimum, maximum)
                )

            def on_style(widget, *_):
                value = style_values[widget.get_selected()]
                self.settings.set("lock_screen", "clock_style", value)
                # height applies to stretched and tall; thickness only to tall
                for shape_row, only_tall in zip(shape_rows, (False, True)):
                    shape_row.set_sensitive(
                        value == "tall" or (value == "stretched" and not only_tall)
                    )

            style_row.connect("notify::selected", on_style)
            on_style(style_row)

            return page

    def _spin_row(self, group, title, subtitle, key, minimum, maximum):
        row = Adw.ActionRow()
        row.set_title(title)
        row.set_subtitle(subtitle)
        adjustment = Gtk.Adjustment.new(
            float(self.settings.get("lock_screen", key)),
            minimum, maximum, 1.0, 10.0, 0.0,
        )
        spin = Gtk.SpinButton.new(adjustment, 1.0, 0)
        spin.set_valign(Gtk.Align.CENTER)
        spin.connect(
            "value-changed",
            lambda widget: self.settings.set(
                "lock_screen", key, widget.get_value_as_int()
            ),
        )
        row.add_suffix(spin)
        group.add(row)
        return row

    def _user_picture_page(self):
        page = self._page(
            "User Picture",
            "Configure account avatars displayed by the MacTahoe greeter.",
        )

        group = self._group(page, "Account avatar")

        self._switch_row(
            group,
            "Show user pictures",
            "Display account avatars on the login screen.",
            "user_picture",
            "enabled",
        )

        row = Adw.ActionRow()
        row.set_title("Avatar size")
        row.set_subtitle("Avatar diameter in pixels")

        adjustment = Gtk.Adjustment.new(
            float(self.settings.get("user_picture", "size")),
            40.0,
            160.0,
            1.0,
            8.0,
            0.0,
        )
        spin = Gtk.SpinButton.new(adjustment, 1.0, 0)
        spin.set_valign(Gtk.Align.CENTER)
        spin.connect(
            "value-changed",
            lambda widget: self.settings.set(
                "user_picture",
                "size",
                widget.get_value_as_int(),
            ),
        )
        row.add_suffix(spin)
        group.add(row)

        return page

    def _login_options_page(self):
        page = self._page(
            "Login Options",
            "Choose how users are presented at the greeter.",
        )
        group = self._group(page, "Login presentation")
        self._combo_row(
            group,
            "Sign-in layout",
            "Select the bundled theme's login layout.",
            "login_options",
            "presentation",
            ["User list", "Username and password"],
        )
        return page

    def _power_options_page(self):
        page = self._page(
            "Power Options",
            "Choose which power actions appear on the login screen.",
        )

        group = self._group(page, "Visible actions")

        self._switch_row(
            group,
            "Restart",
            "Show the restart action.",
            "power_options",
            "restart",
        )

        self._switch_row(
            group,
            "Shut down",
            "Show the shutdown action.",
            "power_options",
            "shutdown",
        )

        return page
    def _on_page_selected(self, _listbox, row):
        if row is None:
            return
        self.stack.set_visible_child_name(row.page_id)
        self.page_title.set_text(row.page_title)
