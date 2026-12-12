from datetime import datetime

from gi.repository import Adw, Gio, GLib, Gtk

from .clockview import ClockView
from .mpris import SpotifyCard
from .notifications import NotificationsPanel
from .status import StatusIcons
from .themes import THEMES
from .weather import WeatherCard


class DebDashWindow(Adw.ApplicationWindow):
    def __init__(self, app, settings, themes):
        super().__init__(application=app)
        self.set_title("DebDash")
        self.set_default_size(1024, 768)
        self._is_fullscreen = True
        self.fullscreen()

        self._settings = settings
        self._themes = themes

        self._theme_action = Gio.SimpleAction.new_stateful(
            "theme",
            GLib.VariantType("s"),
            GLib.Variant.new_string(themes.current or settings.get("theme")),
        )
        self._theme_action.connect("activate", self._on_theme_action)
        self.add_action(self._theme_action)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.set_margin_start(32)
        root.set_margin_end(32)
        root.set_margin_top(20)
        root.set_margin_bottom(28)

        self.set_content(root)

        root.append(self._build_topbar())

        grid = Gtk.Grid()
        grid.set_column_spacing(24)
        grid.set_row_spacing(24)
        grid.set_vexpand(True)
        grid.set_margin_top(16)
        root.append(grid)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        left.set_hexpand(True)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        right.set_hexpand(True)
        grid.attach(left, 0, 0, 1, 1)
        grid.attach(right, 1, 0, 1, 1)

        self.clock_view = ClockView(settings)
        left.append(self.clock_view)
        self.notifications = NotificationsPanel()
        left.append(self.notifications)

        self.spotify = SpotifyCard()
        right.append(self.spotify)
        self.weather_card = WeatherCard(settings, on_temperature=self.clock_view.set_flip_temperature)
        right.append(self.weather_card)

        GLib.timeout_add(1000, self._tick)
        GLib.timeout_add_seconds(30, self._status_tick)
        self._tick()

        self._apply_theme(themes.current or settings.get("theme"))

    def _build_topbar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        bar.set_margin_bottom(6)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        bar.append(spacer)

        self.status_icons = StatusIcons()
        bar.append(self.status_icons)

        self.fullscreen_button = Gtk.ToggleButton()
        self.fullscreen_button.set_icon_name("view-restore-symbolic")
        self.fullscreen_button.set_active(True)
        self.fullscreen_button.set_tooltip_text("Toggle fullscreen")
        self.fullscreen_button.add_css_class("icon-button")
        self.fullscreen_button.connect("toggled", self._on_fullscreen_toggled)
        bar.append(self.fullscreen_button)

        bar.append(self._build_menu_button())
        return bar

    def _on_fullscreen_toggled(self, button) -> None:
        active = button.get_active()
        if active:
            self.fullscreen()
        else:
            self.unfullscreen()
        self._is_fullscreen = active
        button.set_icon_name("view-restore-symbolic" if active else "view-fullscreen-symbolic")

    def _build_menu_button(self) -> Gtk.Widget:
        theme_section = Gio.Menu()
        for theme_id, label in THEMES:
            theme_section.append(label, f"win.theme::{theme_id}")
        menu = Gio.Menu()
        menu.append_section("Theme", theme_section)
        menu.append("Quit", "app.quit")
        button = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)
        button.add_css_class("icon-button")
        button.set_tooltip_text("Settings")
        return button

    def _on_theme_action(self, action, param) -> None:
        theme_id = param.get_string()
        action.set_state(param)
        self._themes.set_theme(theme_id)
        self._apply_theme(theme_id)

    def _apply_theme(self, name) -> None:
        state = self._theme_action.get_state()
        if state is None or state.get_string() != name:
            self._theme_action.set_state(GLib.Variant.new_string(name))
        self.clock_view.set_flip_mode(True)

    def _tick(self) -> bool:
        self.clock_view.update(datetime.now())
        return True

    def _status_tick(self) -> bool:
        self.status_icons.update()
        return True
