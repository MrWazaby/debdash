import os

from gi.repository import Adw, Gio, GLib

from .paths import APP_ID
from .settings import Settings
from .themes import ThemeManager
from .window import DebDashWindow


class DebDashApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.settings = Settings()
        self.themes = ThemeManager(self.settings)
        self.window = None
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)

    def do_activate(self) -> None:
        if self.window is None:
            self.window = DebDashWindow(self, self.settings, self.themes)
        self.themes.apply(self.settings.get("theme"))
        self.window._apply_theme(self.themes.current or "modern")
        self.window.present()
        if os.environ.get("DEBDASH_SMOKE"):
            GLib.timeout_add(1500, self._smoke_check)

    def _smoke_check(self) -> bool:
        win = self.window
        print(
            f"SMOKE_OK mapped={win.get_mapped()} fullscreen={getattr(win, '_is_fullscreen', False)} "
            f"theme={self.themes.current}",
            flush=True,
        )
        self.quit()
        return False
