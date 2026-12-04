from datetime import datetime

from gi.repository import Gtk

from .util import format_clock, format_date, format_date_short, format_weekday


def _make_flip_tile() -> Gtk.Widget:
    tile = Gtk.Overlay()
    tile.add_css_class("flip-tile")
    tile.set_hexpand(True)
    tile.set_vexpand(True)
    digit = Gtk.Label()
    digit.add_css_class("flip-digit")
    tile.set_child(digit)
    seam = Gtk.Box()
    seam.add_css_class("flip-seam")
    seam.set_size_request(-1, 2)
    seam.set_halign(Gtk.Align.FILL)
    seam.set_valign(Gtk.Align.CENTER)
    tile.add_overlay(seam)
    return tile


class ClockView(Gtk.Box):
    """Hero clock. In the Flip theme the big label is replaced by two
    split-flap tiles (HH / MM) plus weekday/date/temperature header."""

    def __init__(self, settings):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.show_seconds = bool(settings.get("show-seconds"))
        settings.connect_changed("show-seconds", lambda v: setattr(self, "show_seconds", bool(v)))

        self.date_label = Gtk.Label()
        self.date_label.add_css_class("muted")
        self.date_label.add_css_class("hero-date")
        self.date_label.set_halign(Gtk.Align.START)
        self.append(self.date_label)

        self.hero_label = Gtk.Label()
        self.hero_label.add_css_class("hero-clock")
        self.hero_label.set_halign(Gtk.Align.START)
        self.append(self.hero_label)

        self.flip_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.weekday_label = Gtk.Label()
        self.weekday_label.add_css_class("flip-weekday")
        self.date_short_label = Gtk.Label()
        self.date_short_label.add_css_class("flip-date")
        self.temp_label = Gtk.Label()
        self.temp_label.add_css_class("flip-temp")
        self.temp_label.set_hexpand(True)
        self.temp_label.set_halign(Gtk.Align.END)
        header.append(self.weekday_label)
        header.append(self.date_short_label)
        header.append(self.temp_label)
        self.flip_box.append(header)

        tiles = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        self.tile_hh = _make_flip_tile()
        self.tile_mm = _make_flip_tile()
        tiles.append(self.tile_hh)
        tiles.append(self.tile_mm)
        tiles.set_vexpand(True)
        self.flip_box.append(tiles)
        self.flip_box.set_visible(False)
        self.append(self.flip_box)

    def set_flip_mode(self, flip: bool) -> None:
        self.flip_box.set_visible(flip)
        self.hero_label.set_visible(not flip)
        self.date_label.set_visible(not flip)

    def set_flip_temperature(self, text: str) -> None:
        self.temp_label.set_text(text)

    def update(self, now: datetime) -> None:
        self.hero_label.set_text(format_clock(now, self.show_seconds))
        self.date_label.set_text(format_date(now).upper())
        self.weekday_label.set_text(format_weekday(now))
        self.date_short_label.set_text(format_date_short(now))
        self._set_tile(self.tile_hh, f"{now.hour:02d}")
        self._set_tile(self.tile_mm, f"{now.minute:02d}")

    @staticmethod
    def _set_tile(tile: Gtk.Overlay, text: str) -> None:
        tile.get_child().set_text(text)
