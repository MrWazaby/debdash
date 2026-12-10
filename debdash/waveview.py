import random

from gi.repository import GLib, Gtk

BAR_COUNT = 24
IDLE_LEVEL = 0.08
TICK_MS = 90


class WaveView(Gtk.DrawingArea):
    """Animated bar spectrum. Bars dance while playing and settle to a flat
    idle line when paused; the bar color follows the widget foreground so it
    adapts to the active theme."""

    def __init__(self):
        super().__init__()
        self.set_hexpand(True)
        self.set_content_height(36)
        self._levels = [IDLE_LEVEL] * BAR_COUNT
        self._playing = False
        self._tick_id = None
        self.set_draw_func(self._draw)

    def set_playing(self, playing: bool) -> None:
        playing = bool(playing)
        if playing == self._playing:
            return
        self._playing = playing
        if playing:
            if self._tick_id is None:
                self._tick_id = GLib.timeout_add(TICK_MS, self._on_tick)
        else:
            if self._tick_id is not None:
                GLib.source_remove(self._tick_id)
                self._tick_id = None
            self._levels = [IDLE_LEVEL] * BAR_COUNT
            self.queue_draw()

    def _on_tick(self) -> bool:
        for i in range(BAR_COUNT):
            target = random.random()
            level = self._levels[i] + (target - self._levels[i]) * 0.6
            self._levels[i] = max(IDLE_LEVEL, min(1.0, level))
        self.queue_draw()
        return True

    def _draw(self, area, cr, width, height) -> None:
        color = self.get_color()
        cr.set_source_rgba(color.red, color.green, color.blue, 0.9)
        bar_w = width / BAR_COUNT
        gap = max(1.0, bar_w * 0.25)
        for i, level in enumerate(self._levels):
            h = max(2.0, level * height)
            cr.rectangle(i * bar_w + gap / 2, (height - h) / 2, bar_w - gap, h)
            cr.fill()
