# DebDash

Fullscreen dashboard home screen for GNOME on Linux tablets running **Phosh**.
Landscape orientation, designed for 1024x768 and up, touch-first. The dashboard
*is* the home screen — there is no app grid.

Stack: **Python + PyGObject, GTK4 + libadwaita**, single fullscreen window.

## Features

- **Hero clock + date**, ticking every second (optional seconds display).
- **Weather** from [Open-Meteo](https://open-meteo.com) (no API key): current
  temp, condition, high/low, wind, humidity, precipitation. Geocoded for the
  configured city/lat-lon. Shows "Weather unavailable" when offline.
- **Notifications** via `org.freedesktop.Notifications` on D-Bus: active
  notifications with app name, summary, body and timestamp; per-row dismiss (X)
  calling `CloseNotification`, plus **Clear all**; empty state when none remain.
- **Spotify control** via MPRIS (`org.mpris.MediaPlayer2.spotify`): play/pause,
  next, previous, repeat, title/artist/album, like toggle, a draggable seek
  bar with elapsed/total time, a compact **vertical volume bar**, and an animated **wave
  spectrum** that dances while the track is playing. Position is polled every
  second.
- **Top bar**: compact clock + date, wifi and battery status (NetworkManager /
  UPower over D-Bus), a **fullscreen on/off button**, and the theme switcher
  (pill buttons).
- **Split-flap clock design with runtime-switchable color schemes** (CSS files
  under `data/themes/`, applied with a `GtkCssProvider`, persisted in
  GSettings): Dark and Light.

## Requirements

- GTK4, libadwaita 1, PyGObject (`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1`)
- An icon theme with symbolic icons (e.g. `adwaita-icon-theme`)
- Python >= 3.10
- Network access only to Open-Meteo; everything else is D-Bus.

## Install (Debian package)

CI builds a `.deb` on every push to `main` (see the `debdash-deb` workflow
artifact) and attaches it to GitHub Releases for `v*.*.*` tags.

```sh
dpkg -i debdash_<version>_all.deb
apt-get install -f   # if needed, to pull python3-gi / gir1.2-gtk-4.0 / gir1.2-adw-1
```

This installs the app under `/usr/share`, the GSettings schema, the `.desktop`
files, the icon, and a `debdash` launcher.

## Run on Phosh (fullscreen autostart)

Copy the autostart entry into your XDG autostart directory so DebDash starts
fullscreen at login:

```sh
mkdir -p ~/.config/autostart
cp /usr/share/applications/com.github.MrWazaby.debdash-autostart.desktop ~/.config/autostart/
```

Log out and back in (or reboot). DebDash opens as a single fullscreen window.
To run it manually instead: `debdash` (or `gtk4-launch com.github.MrWazaby.debdash`).

## Run from source

```sh
git clone https://github.com/MrWazaby/debdash.git
cd debdash
mkdir -p /tmp/debdash-schemas
glib-compile-schemas --targetdir=/tmp/debdash-schemas data/
GSETTINGS_SCHEMA_DIR=/tmp/debdash-schemas python3 -m debdash
```

(The app also works without the compiled schema — it falls back to built-in
defaults — but compiling it lets GSettings persist your choices.)

## Settings (GSettings)

Schema: `com.github.MrWazaby.debdash`

| Key             | Type | Default   | Purpose                                        |
|-----------------|------|-----------|------------------------------------------------|
| `theme`         | s    | `dark`    | one of `dark light`                            |
| `weather-city`  | s    | `Paris`   | city name shown/geocoded (when lat/lon are 0)  |
| `weather-lat`   | d    | `48.8566` | weather latitude                               |
| `weather-lon`   | d    | `2.3522`  | weather longitude                              |
| `show-seconds`  | b    | `false`   | show seconds on the hero clock                 |

```sh
gsettings set com.github.MrWazaby.debdash theme light
gsettings set com.github.MrWazaby.debdash weather-city "Lisbon"
gsettings set com.github.MrWazaby.debdash show-seconds true
```

## Development

```sh
pip install ruff pytest
ruff check .
python -m compileall debdash tests
python -m pytest tests -k "not smoke"     # unit tests
python -m pytest tests/test_smoke.py       # headless Xvfb smoke test (needs xvfb, dbus-x11)
```

The smoke test launches the app under `xvfb-run` with `DEBDASH_SMOKE=1`; the app
maps its window fullscreen, prints `SMOKE_OK ... fullscreen=True`, and quits.

Packaging:

```sh
bash packaging/build-deb.sh 0.1.0   # -> dist/debdash_0.1.0_all.deb
```

## CI/CD

- `.github/workflows/build.yml` — on every push/PR to `main`: ruff lint,
  compile check, unit tests, Xvfb headless smoke test, then builds the `.deb`
  and uploads it as the `debdash-deb` artifact.
- `.github/workflows/release.yml` — on tags `v*.*.*`: bumps the version from
  the tag, builds the `.deb`, generates a changelog from commits since the
  previous tag, and creates a GitHub Release with the `.deb` and a
  `checksums.txt` attached.
