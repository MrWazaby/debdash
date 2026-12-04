from debdash.wmo import describe


def test_clear_sky():
    label, icon = describe(0)
    assert label == "Clear sky"
    assert icon == "weather-clear-symbolic"


def test_partly_cloudy():
    label, icon = describe(2)
    assert label == "Partly cloudy"
    assert icon == "weather-few-clouds-symbolic"


def test_thunderstorm():
    label, icon = describe(95)
    assert "Thunderstorm" in label
    assert icon == "weather-storm-symbolic"


def test_unknown_code_falls_back():
    label, icon = describe(1234)
    assert label == "Unknown"
    assert icon


def test_bad_code_falls_back():
    assert describe(None)[0] == "Unknown"
    assert describe("nonsense")[0] == "Unknown"


def test_string_code_accepted():
    assert describe("3")[0] == "Overcast"
