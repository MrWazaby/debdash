from debdash.mpris_parse import clamp_volume, is_playing, parse_metadata


def test_parse_full_metadata():
    md = {
        "xesam:title": "Midnight City",
        "xesam:artist": ["M83"],
        "xesam:album": "Hurry Up, We're Dreaming",
        "mpris:length": 243_000_000,
        "mpris:artUrl": "file:///tmp/cover.jpg",
        "mpris:trackid": "/org/mpris/MediaPlayer2/Track/42",
    }
    parsed = parse_metadata(md)
    assert parsed["title"] == "Midnight City"
    assert parsed["artist"] == "M83"
    assert parsed["album"] == "Hurry Up, We're Dreaming"
    assert parsed["length_us"] == 243_000_000
    assert parsed["art_url"] == "file:///tmp/cover.jpg"
    assert parsed["track_id"] == "/org/mpris/MediaPlayer2/Track/42"


def test_parse_multiple_artists_joined():
    parsed = parse_metadata({"xesam:artist": ["A", "B"]})
    assert parsed["artist"] == "A, B"


def test_parse_missing_fields_defaults():
    parsed = parse_metadata({})
    assert parsed["title"] == "Unknown title"
    assert parsed["artist"] == "Unknown artist"
    assert parsed["album"] == ""
    assert parsed["length_us"] == 0
    parsed_none = parse_metadata(None)
    assert parsed_none["title"] == "Unknown title"


def test_is_playing():
    assert is_playing({"PlaybackStatus": "Playing"})
    assert not is_playing({"PlaybackStatus": "Paused"})
    assert not is_playing({})


def test_clamp_volume():
    assert clamp_volume(0.5) == 0.5
    assert clamp_volume(0) == 0.0
    assert clamp_volume(1) == 1.0
    assert clamp_volume(1.7) == 1.0
    assert clamp_volume(-0.2) == 0.0
    assert clamp_volume(None) == 1.0
    assert clamp_volume("loud") == 1.0
    assert clamp_volume("0.3") == 0.3
