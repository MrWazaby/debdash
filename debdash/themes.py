from gi.repository import Adw, Gdk, GLib, Gtk

from .paths import theme_path

THEMES = [
    ("modern", "Modern"),
    ("flip", "Flip"),
    ("sunset", "Sunset"),
    ("retro", "Retro"),
    ("neon", "Neon"),
    ("paper", "Paper"),
]

THEME_IDS = [t[0] for t in THEMES]
LIGHT_THEMES = {"paper"}

FALLBACK_CSS = b"window { background-color: #0b0f1a; color: #f1f5f9; }"


class ThemeManager:
    """Loads per-theme CSS files with a GtkCssProvider and persists the choice
    in GSettings."""

    def __init__(self, settings):
        self.settings = settings
        self.provider = None
        self.current = None
        settings.connect_changed("theme", self.apply)

    def apply(self, name: str) -> None:
        if name not in THEME_IDS:
            name = "modern"
        display = Gdk.Display.get_default()
        if display is None:
            self.current = name
            return
        provider = Gtk.CssProvider()
        path = theme_path(name)
        try:
            provider.load_from_path(path)
        except GLib.Error:
            provider.load_from_data(FALLBACK_CSS, len(FALLBACK_CSS))
        if self.provider is not None:
            Gtk.StyleContext.remove_provider_for_display(display, self.provider)
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.provider = provider
        self.current = name
        try:
            scheme = Adw.ColorScheme.PREFER_LIGHT if name in LIGHT_THEMES else Adw.ColorScheme.FORCE_DARK
            Adw.StyleManager.get_default().set_color_scheme(scheme)
        except GLib.Error:
            pass

    def set_theme(self, name: str) -> None:
        if name not in THEME_IDS:
            return
        self.settings.set("theme", name)
        self.apply(name)
