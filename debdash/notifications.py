from gi.repository import Gio, GLib, Gtk

from .notif_parse import parse_notification
from .util import format_hhmm

BUS_NAME = "org.freedesktop.Notifications"
OBJECT_PATH = "/org/freedesktop/Notifications"
IFACE = "org.freedesktop.Notifications"
FALLBACK_ICON = "preferences-system-notifications-symbolic"


class NotificationsPanel(Gtk.Box):
    """Active notifications from org.freedesktop.Notifications.

    The panel keeps its own store driven by the Notify / NotificationClosed
    signals, so notifications appear live even on daemons that do not
    implement the non-standard GetNotifications method (used only as an
    initial seed when available). Newest first.
    """

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.set_hexpand(True)
        self.set_vexpand(True)

        self._conn = None
        try:
            self._conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error:
            pass

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        bell = Gtk.Image.new_from_icon_name(FALLBACK_ICON)
        bell.set_pixel_size(14)
        bell.add_css_class("muted")
        title = Gtk.Label(label="NOTIFICATIONS")
        title.add_css_class("muted")
        title.add_css_class("section-title")
        self.clear_button = Gtk.Button(label="Clear all")
        self.clear_button.add_css_class("clear-all")
        self.clear_button.set_halign(Gtk.Align.END)
        self.clear_button.set_hexpand(True)
        self.clear_button.connect("clicked", lambda _b: self.clear_all())
        header.append(bell)
        header.append(title)
        header.append(self.clear_button)
        self.append(header)

        self.list_box = Gtk.ListBox()
        self.list_box.set_selection_mode(Gtk.SelectionMode.NONE)
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scrolled.set_child(self.list_box)
        self.append(scrolled)

        self.empty_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.empty_box.add_css_class("card")
        self.empty_box.add_css_class("empty-state")
        self.empty_box.set_halign(Gtk.Align.CENTER)
        self.empty_box.set_valign(Gtk.Align.CENTER)
        empty_icon = Gtk.Image.new_from_icon_name(FALLBACK_ICON)
        empty_icon.set_pixel_size(20)
        self.empty_label = Gtk.Label(label="No notifications")
        self.empty_box.append(empty_icon)
        self.empty_box.append(self.empty_label)
        self.append(self.empty_box)

        self._store = []
        self._next_synthetic_id = 0
        if self._conn is not None:
            self._conn.signal_subscribe(
                BUS_NAME, IFACE, "Notify", OBJECT_PATH, None,
                Gio.DBusSignalFlags.NONE, self._on_notify,
            )
            self._conn.signal_subscribe(
                BUS_NAME, IFACE, "NotificationClosed", OBJECT_PATH, None,
                Gio.DBusSignalFlags.NONE, self._on_closed,
            )
        self.refresh()

    def _call(self, method: str, params=None):
        if self._conn is None:
            return None
        try:
            return self._conn.call_sync(
                BUS_NAME, OBJECT_PATH, IFACE, method, params,
                None, Gio.DBusCallFlags.NONE, -1, None,
            )
        except GLib.Error:
            return None

    def refresh(self) -> None:
        """Seed the store from GetNotifications when the daemon supports it."""
        res = self._call("GetNotifications")
        if res is not None:
            known = {n["id"] for n in self._store}
            for raw in res.unpack()[0]:
                parsed = parse_notification(raw)
                if parsed is None or parsed["id"] in known:
                    continue
                known.add(parsed["id"])
                match = next(
                    (x for x in self._store if x["id"] < 0
                     and x["app"] == parsed["app"]
                     and x["summary"] == parsed["summary"]
                     and x["body"] == parsed["body"]),
                    None,
                )
                if match is not None:
                    match["id"] = parsed["id"]
                else:
                    self._store.append(parsed)
        self._render()

    def _on_notify(self, conn, sender, path, iface, signal, params) -> None:
        values = params.unpack()
        parsed = parse_notification(values)
        if parsed is None:
            return
        if parsed["id"] is None:
            self._next_synthetic_id -= 1
            parsed["id"] = self._next_synthetic_id
        replaces_id = int(values[1]) if len(values) > 1 else 0
        GLib.idle_add(self._store_notify, parsed, replaces_id)

    def _store_notify(self, n: dict, replaces_id: int) -> bool:
        drop = {n["id"], replaces_id} if replaces_id else {n["id"]}
        self._store = [x for x in self._store if x["id"] not in drop]
        self._store.insert(0, n)
        self._render()
        return False

    def _on_closed(self, conn, sender, path, iface, signal, params) -> None:
        nid = params.unpack()[0]
        GLib.idle_add(self._store_closed, nid)

    def _store_closed(self, notification_id: int) -> bool:
        self._store = [x for x in self._store if x["id"] != notification_id]
        self._render()
        return False

    def _render(self) -> None:
        child = self.list_box.get_first_child()
        while child is not None:
            nxt = child.get_next()
            self.list_box.remove(child)
            child = nxt
        for n in self._store:
            self._add_row(n)
        self._update_empty_state()

    def _add_row(self, n: dict) -> None:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        row.add_css_class("card")
        row.add_css_class("notif-row")
        if n["icon"] and "/" in n["icon"]:
            image = Gtk.Image.new_from_file(n["icon"])
        else:
            image = Gtk.Image.new_from_icon_name(n["icon"] or FALLBACK_ICON)
        image.set_pixel_size(22)
        image.add_css_class("accent")
        image.set_valign(Gtk.Align.CENTER)
        row.append(image)

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        text.set_hexpand(True)
        text.set_valign(Gtk.Align.CENTER)
        headline = Gtk.Label(label=f"{n['app']} \u00b7 {n['summary']}" if n["summary"] else n["app"])
        headline.add_css_class("notif-title")
        headline.set_halign(Gtk.Align.START)
        headline.set_ellipsize(3)
        body = Gtk.Label(label=n["body"])
        body.add_css_class("muted")
        body.set_halign(Gtk.Align.START)
        body.set_ellipsize(3)
        text.append(headline)
        if n["body"]:
            text.append(body)
        row.append(text)

        time_label = Gtk.Label(label=format_hhmm(n["arrived"]))
        time_label.add_css_class("muted")
        time_label.add_css_class("time-label")
        time_label.set_valign(Gtk.Align.CENTER)
        row.append(time_label)

        close = Gtk.Button()
        close.set_icon_name("window-close-symbolic")
        close.set_tooltip_text("Dismiss")
        close.add_css_class("icon-button")
        close.set_valign(Gtk.Align.CENTER)
        close.connect("clicked", lambda _b, nid=n["id"]: self.dismiss(nid))
        row.append(close)

        self.list_box.append(row)

    def dismiss(self, notification_id: int) -> None:
        self._call("CloseNotification", GLib.Variant("(u)", (notification_id,)))
        self._store = [x for x in self._store if x["id"] != notification_id]
        self._render()

    def clear_all(self) -> None:
        for n in list(self._store):
            self._call("CloseNotification", GLib.Variant("(u)", (n["id"],)))
        self._store = []
        self._render()

    def _update_empty_state(self) -> None:
        empty = not self._store
        self.empty_box.set_visible(empty)
        self.clear_button.set_visible(not empty)
