"""WMO weather interpretation codes -> (label, symbolic icon name). Pure module."""

CODES = {
    0: ("Clear sky", "weather-clear-symbolic"),
    1: ("Mainly clear", "weather-clear-symbolic"),
    2: ("Partly cloudy", "weather-few-clouds-symbolic"),
    3: ("Overcast", "weather-overcast-symbolic"),
    45: ("Fog", "weather-fog-symbolic"),
    48: ("Depositing rime fog", "weather-fog-symbolic"),
    51: ("Light drizzle", "weather-showers-symbolic"),
    53: ("Drizzle", "weather-showers-symbolic"),
    55: ("Dense drizzle", "weather-showers-symbolic"),
    56: ("Freezing drizzle", "weather-showers-symbolic"),
    57: ("Dense freezing drizzle", "weather-showers-symbolic"),
    61: ("Light rain", "weather-showers-symbolic"),
    63: ("Rain", "weather-showers-symbolic"),
    65: ("Heavy rain", "weather-showers-symbolic"),
    66: ("Freezing rain", "weather-showers-symbolic"),
    67: ("Heavy freezing rain", "weather-showers-symbolic"),
    71: ("Light snow", "weather-snow-symbolic"),
    73: ("Snow", "weather-snow-symbolic"),
    75: ("Heavy snow", "weather-snow-symbolic"),
    77: ("Snow grains", "weather-snow-symbolic"),
    80: ("Light rain showers", "weather-showers-scattered-symbolic"),
    81: ("Rain showers", "weather-showers-scattered-symbolic"),
    82: ("Violent rain showers", "weather-showers-scattered-symbolic"),
    85: ("Snow showers", "weather-snow-symbolic"),
    86: ("Heavy snow showers", "weather-snow-symbolic"),
    95: ("Thunderstorm", "weather-storm-symbolic"),
    96: ("Thunderstorm with hail", "weather-storm-symbolic"),
    99: ("Heavy thunderstorm with hail", "weather-storm-symbolic"),
}

FALLBACK = ("Unknown", "weather-overcast-symbolic")


def describe(code) -> tuple[str, str]:
    try:
        return CODES.get(int(code), FALLBACK)
    except (TypeError, ValueError):
        return FALLBACK
