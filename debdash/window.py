from datetime import datetime

from gi.repository import Adw, GLib, Gtk

from .clockview import ClockView
from .mpris import SpotifyCard
from .notifications import NotificationsPanel
from .status import StatusIcons
from .themes import THEMES
from .util import format_clock, format_date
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

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        root.set_margin_start(28)
        root.set_margin_end(28)
        root.set_margin_top(14)
        root.set_margin_bottom(22)

        overlay = Gtk.Overlay()
        overlay.set_child(root)
        self.scanlines = Gtk.Box()
        self.scanlines.add_css_class("scanlines")
        self.scanlines.set_halign(Gtk.Align.FILL)
        self.scanlines.set_valign(Gtk.Align.FILL)
        self.scanlines.set_visible(False)
        overlay.add_overlay(self.scanlines)
        self.set_content(overlay)

        root.append(self._build_topbar())

        grid = Gtk.Grid()
        grid.set_column_spacing(20)
        grid.set_row_spacing(0)
        grid.set_vexpand(True)
        grid.set_margin_top(10)
        root.append(grid)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        left.set_hexpand(True)
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        right.set_hexpand(True)
        grid.attach(left, 0, 0, 1, 1)
        grid.attach(right, 1, 0, 1, 1)

        self.clock_view = ClockView(settings)
        left.append(self.clock_view)
        self.weather_card = WeatherCard(settings, on_temperature=self.clock_view.set_flip_temperature)
        left.append(self.weather_card)

        self.notifications = NotificationsPanel()
        right.append(self.notifications)
        self.spotify = SpotifyCard()
        right.append(self.spotify)

        GLib.timeout_add(1000, self._tick)
        GLib.timeout_add_seconds(30, self._status_tick)
        self._tick()

        self._apply_theme(themes.current or settings.get("theme"))

    def _build_topbar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        bar.set_margin_bottom(6)

        self.top_clock = Gtk.Label(label="")
        self.top_clock.add_css_class("topbar-clock")
        self.top_date = Gtk.Label(label="")
        self.top_date.add_css_class("muted")
        bar.append(self.top_clock)
        bar.append(self.top_date)

        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        bar.append(spacer)

        self.status_icons = StatusIcons()
        bar.append(self.status_icons)

        self._pill_buttons = {}
        pills = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for theme_id, label in THEMES:
            pill = Gtk.ToggleButton(label=label)
            pill.add_css_class("pill")
            pill.set_tooltip_text(f"{label} theme")
            pill.connect("toggled", self._on_pill_toggled, theme_id)
            self._pill_buttons[theme_id] = pill
            pills.append(pill)
        bar.append(pills)
        return bar

    def _on_pill_toggled(self, button, theme_id) -> None:
        if not button.get_active():
            return
        for tid, pill in self._pill_buttons.items():
            if tid != theme_id and pill.get_active():
                pill.set_active(False)
        self._themes.set_theme(theme_id)
        self._apply_theme(theme_id)

    def _apply_theme(self, name) -> None:
        for tid, pill in self._pill_buttons.items():
            active = tid == name
            if pill.get_active() != active:
                pill.set_active(active)
        self.clock_view.set_flip_mode(name == "flip")
        self.scanlines.set_visible(name == "retro")

    def _tick(self) -> bool:
        now = datetime.now()
        self.clock_view.update(now)
        self.top_clock.set_text(format_clock(now))
        self.top_date.set_text(format_date(now))
        return True

    def _status_tick(self) -> bool:
        self.status_icons.update()
        return True
