"""Pure helpers for unpacking MPRIS property dicts. No GTK imports."""


def parse_metadata(metadata) -> dict:
    md = metadata or {}

    def text(key, default=""):
        value = md.get(key)
        if value is None or value == "":
            return default
        return str(value)

    artist = md.get("xesam:artist", "")
    if isinstance(artist, (list, tuple)):
        artist = ", ".join(str(a) for a in artist if a)
    artist = str(artist) if artist else ""

    try:
        length_us = int(md.get("mpris:length") or 0)
    except (TypeError, ValueError):
        length_us = 0

    return {
        "title": text("xesam:title", "Unknown title"),
        "artist": artist or "Unknown artist",
        "album": text("xesam:album"),
        "length_us": length_us,
        "art_url": text("mpris:artUrl"),
        "track_id": text("mpris:trackid"),
    }


def is_playing(props: dict) -> bool:
    return props.get("PlaybackStatus") == "Playing"


def clamp_volume(value) -> float:
    try:
        volume = float(value)
    except (TypeError, ValueError):
        return 1.0
    return max(0.0, min(1.0, volume))
