"""Pure helper for unpacking org.freedesktop.Notifications.GetNotifications rows."""

import time


def parse_notification(raw) -> dict | None:
    """raw is one element of the returned array of structs:
    (id u, app_name s, replaces_id u, app_icon s, summary s, body s,
     actions as, hints a{sv}, expire_timeout i)
    """
    try:
        nid, app_name, _replaces, app_icon, summary, body = raw[0], raw[1], raw[2], raw[3], raw[4], raw[5]
    except (IndexError, TypeError):
        return None
    return {
        "id": int(nid),
        "app": str(app_name) if app_name else "Unknown app",
        "icon": str(app_icon) if app_icon else "",
        "summary": str(summary) if summary else "",
        "body": str(body) if body else "",
        "arrived": time.time(),
    }
