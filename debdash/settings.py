from gi.repository import Gio, GLib

from .paths import APP_ID

DEFAULTS = {
    "theme": "modern",
    "weather-city": "Paris",
    "weather-lat": 48.8566,
    "weather-lon": 2.3522,
    "show-seconds": False,
}

_STRING_KEYS = {"theme", "weather-city"}
_DOUBLE_KEYS = {"weather-lat", "weather-lon"}
_BOOL_KEYS = {"show-seconds"}


class Settings:
    """Thin typed wrapper over GSettings with an in-memory fallback so the app
    still runs when the schema is not installed (e.g. running from a checkout)."""

    def __init__(self):
        try:
            self._gio = Gio.Settings.new(APP_ID)
        except GLib.Error:
            self._gio = None
        self._mem = dict(DEFAULTS)
        self._handlers = {}

    def get(self, key: str):
        if key in self._mem and self._gio is None:
            return self._mem[key]
        if self._gio is None:
            return DEFAULTS[key]
        if key in _STRING_KEYS:
            return self._gio.get_string(key)
        if key in _DOUBLE_KEYS:
            return self._gio.get_double(key)
        if key in _BOOL_KEYS:
            return self._gio.get_boolean(key)
        raise KeyError(key)

    def set(self, key: str, value) -> None:
        if self._gio is not None:
            if key in _STRING_KEYS:
                self._gio.set_string(key, str(value))
            elif key in _DOUBLE_KEYS:
                self._gio.set_double(key, float(value))
            elif key in _BOOL_KEYS:
                self._gio.set_boolean(key, bool(value))
            else:
                raise KeyError(key)
        else:
            self._mem[key] = value
        handler = self._handlers.get(key)
        if handler is not None:
            handler(value)

    def connect_changed(self, key: str, callback) -> None:
        self._handlers[key] = callback
        if self._gio is not None:
            self._gio.connect(f"changed::{key}", lambda _s, k: callback(self.get(k)))
