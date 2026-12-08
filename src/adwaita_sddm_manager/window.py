"""Libadwaita main window and settings pages."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk

from .settings import SettingsStore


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
        self.set_default_size(980, 680)
        self.settings = SettingsStore()

        split = Adw.NavigationSplitView()
        split.set_min_sidebar_width(210)
        split.set_max_sidebar_width(260)
        split.set_sidebar_width_fraction(0.24)
        split.set_sidebar(self._build_sidebar())
        split.set_content(self._build_content())
        self.set_content(split)

    def _build_sidebar(self):
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar.set_margin_top(18)
        sidebar.set_margin_bottom(18)
        sidebar.set_margin_start(12)
        sidebar.set_margin_end(12)

        heading = Adw.HeaderBar()
        heading.set_title_widget(Gtk.Label(label="Adwaita SDDM Manager", css_classes=["title"]))
        sidebar.append(heading)

        self.nav_list = Gtk.ListBox()
        self.nav_list.add_css_class("navigation-sidebar")
        self.nav_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        for index, (page_id, title, icon_name) in enumerate(self.PAGES):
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
            self.nav_list.append(row)
        self.nav_list.connect("row-selected", self._on_page_selected)
        sidebar.append(self.nav_list)
        self.nav_list.select_row(self.nav_list.get_row_at_index(0))

        note = Gtk.Label(
            label="Configure the Adwaita Tahoe login screen",
            wrap=True,
            xalign=0,
        )
        note.add_css_class("dim-label")
        note.set_margin_start(8)
        note.set_margin_end(8)
        sidebar.append(note)
        return Adw.NavigationPage.new(sidebar, "Settings")

    def _build_content(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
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
        root.append(toolbar)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        footer.set_halign(Gtk.Align.END)
        footer.set_margin_top(12)
        footer.set_margin_bottom(18)
        footer.set_margin_start(24)
        footer.set_margin_end(24)
        status = Gtk.Label(label="Local settings prototype · SDDM apply is not connected yet")
        status.add_css_class("dim-label")
        status.set_wrap(True)
        footer.append(status)
        root.append(footer)
        return Adw.NavigationPage.new(root, "Adwaita SDDM Manager")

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

    def _lock_screen_page(self):
        page = self._page("Lock Screen", "Personalize the appearance of the SDDM greeter.")
        appearance = self._group(page, "Appearance", "Wallpaper and clock options.")
        self._combo_row(
            appearance, "Wallpaper display", "How the background image is fitted.",
            "lock_screen", "wallpaper_mode", ["Fill", "Fit", "Center"],
        )
        self._switch_row(
            appearance, "Show large clock", "Display the clock on the login screen.",
            "lock_screen", "clock_enabled",
        )
        clock = self._group(page, "Clock", "Clock typography is coming in a later milestone.")
        row = Adw.ActionRow()
        row.set_title("Clock size")
        row.set_subtitle(f"Current prototype value: {self.settings.get('lock_screen', 'clock_size')} px")
        row.set_activatable(False)
        clock.add(row)
        return page

    def _user_picture_page(self):
        page = self._page("User Picture", "Choose whether the greeter displays account avatars.")
        group = self._group(page, "Account avatar")
        self._switch_row(
            group, "Show user pictures",
            "Availability depends on the SDDM user model and theme support.",
            "user_picture", "enabled",
        )
        return page

    def _login_options_page(self):
        page = self._page("Login Options", "Choose how users are presented at the greeter.")
        group = self._group(page, "Login presentation")
        self._combo_row(
            group, "Sign-in layout", "Select the bundled theme's login layout.",
            "login_options", "presentation", ["User list", "Username and password"],
        )
        return page

    def _power_options_page(self):
        page = self._page("Power Options", "Control which supported actions appear on the greeter.")
        group = self._group(page, "Visible actions")
        self._switch_row(group, "Sleep", "Show the sleep action when supported.", "power_options", "sleep")
        self._switch_row(group, "Restart", "Show the restart action when supported.", "power_options", "restart")
        self._switch_row(group, "Shut down", "Show the shutdown action when supported.", "power_options", "shutdown")
        return page

    def _on_page_selected(self, _listbox, row):
        if row is None:
            return
        self.stack.set_visible_child_name(row.page_id)
        self.page_title.set_text(row.get_child().get_last_child().get_text())
