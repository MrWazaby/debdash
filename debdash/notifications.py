from gi.repository import Gio, GLib, Gtk

from .notif_parse import parse_notification
from .util import format_hhmm

BUS_NAME = "org.freedesktop.Notifications"
OBJECT_PATH = "/org/freedesktop/Notifications"
IFACE = "org.freedesktop.Notifications"
FALLBACK_ICON = "preferences-system-notifications-symbolic"


class NotificationsPanel(Gtk.Box):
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

        self._rows = {}
        if self._conn is not None:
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
        res = self._call("GetNotifications")
        notifications = []
        if res is not None:
            for raw in res.unpack()[0]:
                parsed = parse_notification(raw)
                if parsed is not None:
                    notifications.append(parsed)
        for row_id in list(self._rows):
            self.list_box.remove(self._rows.pop(row_id))
        for n in notifications:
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
        headline = Gtk.Label(label=f"{n['app']} · {n['summary']}" if n["summary"] else n["app"])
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
        self._rows[n["id"]] = row

    def dismiss(self, notification_id: int) -> None:
        self._call("CloseNotification", GLib.Variant("(u)", (notification_id,)))
        self._remove_row(notification_id)

    def clear_all(self) -> None:
        for nid in list(self._rows):
            self._call("CloseNotification", GLib.Variant("(u)", (nid,)))
            self._remove_row(nid)

    def _on_closed(self, conn, sender, path, iface, signal, params) -> None:
        nid = params.unpack()[0]
        GLib.idle_add(self._remove_row, nid)

    def _remove_row(self, notification_id: int) -> bool:
        row = self._rows.pop(notification_id, None)
        if row is not None:
            self.list_box.remove(row)
        self._update_empty_state()
        return False

    def _update_empty_state(self) -> None:
        empty = not self._rows
        self.empty_box.set_visible(empty)
        self.clear_button.set_visible(not empty)
