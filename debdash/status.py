from gi.repository import Gio, GLib, Gtk

NM = "org.freedesktop.NetworkManager"
NM_PATH = "/org/freedesktop/NetworkManager"
UPOWER = "org.freedesktop.UPower"
UP_PATH = "/org/freedesktop/UPower/devices/DisplayDevice"
UP_IFACE = "org.freedesktop.UPower.Device"


class StatusIcons(Gtk.Box):
    """Wifi + battery indicators in the top bar. NetworkManager and UPower
    expose their APIs on the system bus, so read them over that bus."""

    BUS_TYPE = Gio.BusType.SYSTEM

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.set_valign(Gtk.Align.CENTER)
        self.wifi_icon = Gtk.Image.new_from_icon_name("network-offline-symbolic")
        self.wifi_icon.set_pixel_size(17)
        self.wifi_icon.add_css_class("muted")
        self.battery_icon = Gtk.Image.new_from_icon_name("battery-missing-symbolic")
        self.battery_icon.set_pixel_size(20)
        self.battery_icon.add_css_class("muted")
        self.battery_label = Gtk.Label(label="")
        self.battery_label.add_css_class("muted")
        self.battery_label.add_css_class("time-label")
        self.append(self.wifi_icon)
        self.append(self.battery_icon)
        self.append(self.battery_label)
        self.update()

    def update(self) -> None:
        try:
            bus = Gio.bus_get_sync(self.BUS_TYPE, None)
            self._update_wifi(bus)
            self._update_battery(bus)
        except GLib.Error:
            self.wifi_icon.set_from_icon_name("network-offline-symbolic")

    def _update_wifi(self, bus) -> None:
        try:
            props = bus.call_sync(
                NM, NM_PATH, "org.freedesktop.DBus.Properties", "GetAll",
                GLib.Variant("(s)", (NM,)), GLib.VariantType("(a{sv})"),
                Gio.DBusCallFlags.NONE, 2000, None,
            ).unpack()[0]
            wireless = bool(props.get("WirelessEnabled", False))
            connectivity = int(props.get("Connectivity", 0))
            if not wireless:
                icon = "network-wireless-offline-symbolic"
            elif connectivity == 4:
                icon = "network-wireless-symbolic"
            elif connectivity == 3:
                icon = "network-wireless-symbolic"
            else:
                icon = "network-offline-symbolic"
        except GLib.Error:
            icon = "network-offline-symbolic"
        self.wifi_icon.set_from_icon_name(icon)

    def _update_battery(self, bus) -> None:
        try:
            props = bus.call_sync(
                UPOWER, UP_PATH, "org.freedesktop.DBus.Properties", "GetAll",
                GLib.Variant("(s)", (UP_IFACE,)), GLib.VariantType("(a{sv})"),
                Gio.DBusCallFlags.NONE, 2000, None,
            ).unpack()[0]
            pct = int(props.get("Percentage", 0))
            icon = str(props.get("IconName") or "battery-missing-symbolic")
            self.battery_icon.set_from_icon_name(icon)
            self.battery_label.set_text(f"{pct}%")
        except GLib.Error:
            self.battery_icon.set_from_icon_name("battery-missing-symbolic")
            self.battery_label.set_text("")
