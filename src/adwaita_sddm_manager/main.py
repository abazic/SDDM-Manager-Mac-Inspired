"""Application entry point."""

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio

from . import APP_ID
from .window import MainWindow


class Application(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )

    def do_activate(self):
        window = self.props.active_window
        if window is None:
            window = MainWindow(application=self)
        window.present()


def main():
    app = Application()
    return app.run(None)


if __name__ == "__main__":
    raise SystemExit(main())
