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


class MainWindow(Adw.ApplicationWindow):
    PAGES = [
        ("lock-screen", "Lock Screen", "preferences-desktop-wallpaper-symbolic"),
        ("user-picture", "User Picture", "avatar-default-symbolic"),
        ("login-options", "Login Options", "system-users-symbolic"),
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
            label="Customize the Adwaita Tahoe login screen.",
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
        self.stack.add_named(self._login_options_page(), "login-options")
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

    def _on_apply_clicked(self, _button):
        dialog = Adw.MessageDialog.new(
            self,
            "Apply backend is not ready",
            "Your settings are saved locally, but this version cannot install "
            "the Adwaita Tahoe theme or change SDDM configuration yet. "
            "No system files have been modified.",
        )
        dialog.add_response("close", "Close")
        dialog.set_default_response("close")
        dialog.present()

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
            "Personalize the appearance of the SDDM greeter.",
        )
        appearance = self._group(
            page, "Appearance", "Choose the background and its display mode."
        )
        self._wallpaper_preview(appearance)
        self._wallpaper_row(appearance)
        self._combo_row(
            appearance,
            "Wallpaper display",
            "How the background image is fitted.",
            "lock_screen",
            "wallpaper_mode",
            ["Fill", "Fit", "Center"],
        )
        self._switch_row(
            appearance,
            "Show large clock",
            "Display the clock on the login screen.",
            "lock_screen",
            "clock_enabled",
        )

        clock = self._group(page, "Clock", "Set the size of the login screen clock.")
        row = Adw.ActionRow()
        row.set_title("Clock size")
        row.set_subtitle("Size in pixels")
        adjustment = Gtk.Adjustment.new(
            float(self.settings.get("lock_screen", "clock_size")),
            48.0, 160.0, 1.0, 8.0, 0.0,
        )
        spin = Gtk.SpinButton.new(adjustment, 1.0, 0)
        spin.set_valign(Gtk.Align.CENTER)
        spin.connect(
            "value-changed",
            lambda widget: self.settings.set(
                "lock_screen", "clock_size", widget.get_value_as_int()
            ),
        )
        row.add_suffix(spin)
        clock.add(row)
        self._combo_row(
            clock,
            "Clock position",
            "Place the clock above, with the login card, or below it.",
            "lock_screen",
            "clock_position",
            ["top", "center", "bottom"],
        )
        self._combo_row(
            clock,
            "Clock weight",
            "Choose the clock's font weight.",
            "lock_screen",
            "clock_weight",
            ["light", "normal", "medium", "bold"],
        )

        font_row = Adw.EntryRow()
        font_row.set_title("Clock font family")
        font_row.set_text(self.settings.get("lock_screen", "clock_font"))
        font_row.connect(
            "changed",
            lambda widget: self.settings.set(
                "lock_screen", "clock_font", widget.get_text()
            ),
        )
        clock.add(font_row)

        message_group = self._group(
            page, "Welcome message", "An optional message displayed above the login fields."
        )
        self._switch_row(
            message_group,
            "Show welcome message",
            "Display the custom message on the greeter.",
            "lock_screen",
            "message_enabled",
        )
        message_row = Adw.EntryRow()
        message_row.set_title("Message")
        message_row.set_text(self.settings.get("lock_screen", "message"))
        message_row.set_max_length(1600)
        message_row.connect(
            "changed",
            lambda widget: self.settings.set(
                "lock_screen", "message", widget.get_text()
            ),
        )
        message_group.add(message_row)
        return page

    def _user_picture_page(self):
        page = self._page(
            "User Picture",
            "Choose whether the greeter displays account avatars.",
        )
        group = self._group(page, "Account avatar")
        self._switch_row(
            group,
            "Show user pictures",
            "Availability depends on the SDDM user model and theme support.",
            "user_picture",
            "enabled",
        )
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
            "Control which supported actions appear on the greeter.",
        )
        group = self._group(page, "Visible actions")
        self._switch_row(
            group, "Sleep", "Show the sleep action when supported.",
            "power_options", "sleep",
        )
        self._switch_row(
            group, "Restart", "Show the restart action when supported.",
            "power_options", "restart",
        )
        self._switch_row(
            group, "Shut down", "Show the shutdown action when supported.",
            "power_options", "shutdown",
        )
        return page

    def _on_page_selected(self, _listbox, row):
        if row is None:
            return
        self.stack.set_visible_child_name(row.page_id)
        self.page_title.set_text(row.page_title)
