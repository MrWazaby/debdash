from debdash.notif_parse import parse_notification


def test_parse_full_row():
    raw = (7, "Mail", 0, "mail-unread-symbolic", "3 unread messages", "Weekly notes", [], {}, 0)
    n = parse_notification(raw)
    assert n["id"] == 7
    assert n["app"] == "Mail"
    assert n["icon"] == "mail-unread-symbolic"
    assert n["summary"] == "3 unread messages"
    assert n["body"] == "Weekly notes"
    assert n["arrived"] > 0


def test_parse_empty_fields():
    n = parse_notification((1, "", 0, "", "", "", [], {}, -1))
    assert n["app"] == "Unknown app"
    assert n["icon"] == ""
    assert n["summary"] == ""


def test_parse_garbage_returns_none():
    assert parse_notification(None) is None
    assert parse_notification((1,)) is None


def test_parse_notify_signal_args():
    values = ("Mail", 0, "mail-unread-symbolic", "3 unread messages", "Weekly notes", [], {}, 0)
    n = parse_notification(values)
    assert n["id"] is None
    assert n["app"] == "Mail"
    assert n["icon"] == "mail-unread-symbolic"
    assert n["summary"] == "3 unread messages"
    assert n["body"] == "Weekly notes"


def test_parse_notify_signal_replaces():
    values = ("Mail", 42, "", "updated", "", [], {}, -1)
    n = parse_notification(values)
    assert n["id"] is None
    assert n["summary"] == "updated"
