"""Pure helper for unpacking org.freedesktop.Notifications payloads."""

import time


def parse_notification(raw) -> dict | None:
    """Accept either a GetNotifications row (9 fields, id first):

    (id u, app_name s, replaces_id u, app_icon s, summary s, body s,
     actions as, hints a{sv}, expire_timeout i)

    or the argument list of the Notify signal (8 fields, no id):

    (app_name s, replaces_id u, app_icon s, summary s, body s,
     actions as, hints a{sv}, expire_timeout i)
    """
    if not isinstance(raw, (tuple, list)):
        return None
    if len(raw) >= 9:
        nid = raw[0]
        app_name, app_icon, summary, body = raw[1], raw[3], raw[4], raw[5]
    elif len(raw) == 8:
        nid = None
        app_name, app_icon, summary, body = raw[0], raw[2], raw[3], raw[4]
    else:
        return None
    return {
        "id": int(nid) if nid is not None else None,
        "app": str(app_name) if app_name else "Unknown app",
        "icon": str(app_icon) if app_icon else "",
        "summary": str(summary) if summary else "",
        "body": str(body) if body else "",
        "arrived": time.time(),
    }
