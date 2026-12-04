import json
import threading
import urllib.parse
import urllib.request

from gi.repository import GLib, Gtk

from . import wmo

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
TIMEOUT = 8
REFRESH_MS = 10 * 60 * 1000


def _http_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "debdash/0.1"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def geocode(city: str):
    query = urllib.parse.urlencode({"name": city, "count": 1, "language": "en", "format": "json"})
    data = _http_json(f"{GEOCODE_URL}?{query}")
    results = data.get("results") or []
    if not results:
        raise ValueError(f"city not found: {city}")
    first = results[0]
    return float(first["latitude"]), float(first["longitude"]), str(first.get("name") or city)


def fetch_weather(lat: float, lon: float):
    query = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min",
            "timezone": "auto",
            "forecast_days": 1,
        }
    )
    data = _http_json(f"{FORECAST_URL}?{query}")
    current = data["current"]
    daily = data["daily"]
    label, icon = wmo.describe(current.get("weather_code"))
    return {
        "temp": float(current.get("temperature_2m", 0.0)),
        "humidity": int(current.get("relative_humidity_2m", 0)),
        "precipitation": float(current.get("precipitation", 0.0)),
        "wind": float(current.get("wind_speed_10m", 0.0)),
        "condition": label,
        "icon": icon,
        "high": float(daily["temperature_2m_max"][0]),
        "low": float(daily["temperature_2m_min"][0]),
    }


def _stat_row(icon_name: str) -> tuple[Gtk.Box, Gtk.Label]:
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    image = Gtk.Image.new_from_icon_name(icon_name)
    image.set_pixel_size(16)
    image.add_css_class("muted")
    label = Gtk.Label()
    label.add_css_class("muted")
    label.set_halign(Gtk.Align.START)
    row.append(image)
    row.append(label)
    return row, label


class WeatherCard(Gtk.Box):
    def __init__(self, settings, on_temperature=None):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.add_css_class("card")
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.set_valign(Gtk.Align.FILL)
        self._settings = settings
        self._on_temperature = on_temperature

        self.icon = Gtk.Image.new_from_icon_name("weather-overcast-symbolic")
        self.icon.set_pixel_size(64)
        self.icon.add_css_class("accent")
        self.icon.set_valign(Gtk.Align.CENTER)
        self.append(self.icon)

        middle = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        middle.set_hexpand(True)
        middle.set_valign(Gtk.Align.CENTER)
        self.temp_label = Gtk.Label(label="--°")
        self.temp_label.add_css_class("weather-temp")
        self.temp_label.set_halign(Gtk.Align.START)
        self.condition_label = Gtk.Label(label="Weather unavailable")
        self.condition_label.add_css_class("muted")
        self.condition_label.set_halign(Gtk.Align.START)
        self.hl_label = Gtk.Label(label="")
        self.hl_label.add_css_class("muted")
        self.hl_label.set_halign(Gtk.Align.START)
        middle.append(self.temp_label)
        middle.append(self.condition_label)
        middle.append(self.hl_label)
        self.append(middle)

        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        side.set_valign(Gtk.Align.CENTER)
        self.wind_row, self.wind_label = _stat_row("weather-storm-symbolic")
        self.humidity_row, self.humidity_label = _stat_row("weather-showers-symbolic")
        self.rain_row, self.rain_label = _stat_row("weather-showers-scattered-symbolic")
        side.append(self.wind_row)
        side.append(self.humidity_row)
        side.append(self.rain_row)
        self.append(side)

        GLib.timeout_add(REFRESH_MS, self._refresh_timer)
        self.refresh()

    def _refresh_timer(self) -> bool:
        self.refresh()
        return True

    def refresh(self) -> None:
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self) -> None:
        state = None
        try:
            lat = float(self._settings.get("weather-lat"))
            lon = float(self._settings.get("weather-lon"))
            city = str(self._settings.get("weather-city"))
            if lat == 0.0 and lon == 0.0:
                lat, lon, city = geocode(city)
            state = fetch_weather(lat, lon)
            state["city"] = city
        except Exception:
            state = None
        GLib.idle_add(self._apply, state)

    def _apply(self, state) -> bool:
        if state is None:
            self.temp_label.set_text("--°")
            self.condition_label.set_text("Weather unavailable")
            self.hl_label.set_text("")
            self.wind_label.set_text("--")
            self.humidity_label.set_text("--")
            self.rain_label.set_text("--")
            if self._on_temperature:
                self._on_temperature("")
            return False
        self.temp_label.set_text(f"{state['temp']:.0f}°")
        self.condition_label.set_text(f"{state['condition']}, {state.get('city', '')}".strip(", "))
        self.hl_label.set_text(f"H {state['high']:.0f}° / L {state['low']:.0f}°")
        self.wind_label.set_text(f"{state['wind']:.0f} km/h")
        self.humidity_label.set_text(f"{state['humidity']}%")
        self.rain_label.set_text(f"{state['precipitation']:.1f} mm")
        self.icon.set_from_icon_name(state["icon"])
        if self._on_temperature:
            self._on_temperature(f"{state['temp']:.1f}°C")
        return False
