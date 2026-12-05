import hashlib
import os
import threading
import urllib.parse
import urllib.request

from gi.repository import Gio, GLib, Gtk

from .mpris_parse import is_playing, parse_metadata
from .util import format_duration

BUS_NAME = "org.mpris.MediaPlayer2.spotify"
OBJECT_PATH = "/org/mpris/MediaPlayer2"
PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
PROPS_IFACE = "org.freedesktop.DBus.Properties"


class SpotifyCard(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add_css_class("card")
        self.add_css_class("music-card")
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.set_valign(Gtk.Align.FILL)

        self._props = {}
        self._track = parse_metadata(None)
        self._position_s = 0.0
        self._running = False
        self._liked_tracks = set()
        self._updating_scale = False

        try:
            self._conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        except GLib.Error:
            self._conn = None

        self._build_ui()
        self._connect_signals()
        self.refresh()
        GLib.timeout_add(1000, self._poll)

    def _build_ui(self) -> None:
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        cover = Gtk.Box()
        cover.add_css_class("cover-art")
        cover.set_size_request(160, 160)
        self.cover_icon = Gtk.Image.new_from_icon_name("audio-x-generic-symbolic")
        cover_icon = self.cover_icon
        cover_icon.set_pixel_size(64)
        cover_icon.set_hexpand(True)
        cover_icon.set_vexpand(True)
        cover_icon.set_halign(Gtk.Align.CENTER)
        cover_icon.set_valign(Gtk.Align.CENTER)
        cover.append(cover_icon)
        cover.set_valign(Gtk.Align.CENTER)
        header.append(cover)

        meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        meta.set_hexpand(True)
        meta.set_valign(Gtk.Align.CENTER)
        self.title_label = Gtk.Label(label="Spotify is not running")
        self.title_label.add_css_class("track-title")
        self.title_label.set_halign(Gtk.Align.START)
        self.title_label.set_ellipsize(3)  # Pango.EllipsizeMode.END
        self.sub_label = Gtk.Label(label="")
        self.sub_label.add_css_class("muted")
        self.sub_label.set_halign(Gtk.Align.START)
        self.sub_label.set_ellipsize(3)
        meta.append(self.title_label)
        meta.append(self.sub_label)
        header.append(meta)
        self.append(header)

        seek_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.scale.set_hexpand(True)
        self.scale.set_draw_value(False)
        self.scale.connect("value-changed", self._on_scale_changed)
        seek_box.append(self.scale)
        times = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        self.elapsed_label = Gtk.Label(label="0:00")
        self.elapsed_label.add_css_class("muted")
        self.elapsed_label.add_css_class("time-label")
        self.total_label = Gtk.Label(label="0:00")
        self.total_label.add_css_class("muted")
        self.total_label.add_css_class("time-label")
        self.total_label.set_halign(Gtk.Align.END)
        self.total_label.set_hexpand(True)
        times.append(self.elapsed_label)
        times.append(self.total_label)
        seek_box.append(times)
        self.append(seek_box)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        controls.set_halign(Gtk.Align.CENTER)
        self.repeat_button = self._mk_button(
            "media-playlist-repeat-symbolic", "Toggle repeat", self._toggle_repeat, "control-button", toggle=True)
        self.prev_button = self._mk_button(
            "media-skip-backward-symbolic", "Previous", lambda _b: self._call("Previous"), "control-button")
        self.play_button = self._mk_button(
            "media-playback-start-symbolic", "Play/Pause", lambda _b: self._call("PlayPause"), "play-button")
        self.next_button = self._mk_button(
            "media-skip-forward-symbolic", "Next", lambda _b: self._call("Next"), "control-button")
        self.queue_button = self._mk_button("view-list-symbolic", "Queue", None, "control-button")
        self.like_button = self._mk_button(
            "emblem-favorite-symbolic", "Like", self._toggle_like, "control-button", toggle=True)
        for b in (self.repeat_button, self.prev_button, self.play_button,
                  self.next_button, self.queue_button, self.like_button):
            controls.append(b)
        self.append(controls)

    @staticmethod
    def _mk_button(icon_name, tooltip, handler, css_class, toggle=False):
        button = Gtk.ToggleButton() if toggle else Gtk.Button()
        button.set_icon_name(icon_name)
        button.set_tooltip_text(tooltip)
        button.add_css_class(css_class)
        if handler is not None:
            button.connect("clicked", handler)
        else:
            button.set_sensitive(False)
        return button

    def _connect_signals(self) -> None:
        if self._conn is None:
            return
        self._conn.signal_subscribe(
            BUS_NAME, PROPS_IFACE, "PropertiesChanged", OBJECT_PATH, None,
            Gio.DBusSignalFlags.NONE, self._on_properties_changed,
        )
        self._conn.signal_subscribe(
            "org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
            "/org/freedesktop/DBus", BUS_NAME, Gio.DBusSignalFlags.NONE, self._on_name_owner_changed,
        )

    def _call(self, method: str, params=None) -> None:
        if self._conn is None:
            return
        try:
            self._conn.call_sync(
                BUS_NAME, OBJECT_PATH, PLAYER_IFACE, method, params, None,
                Gio.DBusCallFlags.NONE, -1, None,
            )
        except GLib.Error:
            pass

    def _get(self, prop: str):
        if self._conn is None:
            return None
        try:
            res = self._conn.call_sync(
                BUS_NAME, OBJECT_PATH, PROPS_IFACE, "Get", GLib.Variant("(ss)", (PLAYER_IFACE, prop)),
                GLib.VariantType("(v)"), Gio.DBusCallFlags.NONE, -1, None,
            )
            return res.unpack()[0]
        except GLib.Error:
            return None

    def _get_all(self) -> dict:
        if self._conn is None:
            return {}
        try:
            res = self._conn.call_sync(
                BUS_NAME, OBJECT_PATH, PROPS_IFACE, "GetAll", GLib.Variant("(s)", (PLAYER_IFACE,)),
                GLib.VariantType("(a{sv})"), Gio.DBusCallFlags.NONE, -1, None,
            )
            return res.unpack()[0]
        except GLib.Error:
            return {}

    def refresh(self) -> None:
        props = self._get_all()
        self._running = bool(props)
        if self._running:
            self._props = props
            self._track = parse_metadata(props.get("Metadata"))
            self._position_s = float(props.get("Position", 0) or 0) / 1_000_000.0
        self._apply_ui()

    def _on_name_owner_changed(self, conn, sender, path, iface, signal, params) -> None:
        _name, old_owner, new_owner = params.unpack()
        GLib.idle_add(self.refresh)

    def _on_properties_changed(self, conn, sender, path, iface, signal, params) -> None:
        _iface, changed, _invalidated = params.unpack()
        if changed:
            self._props.update(changed)
            if "Metadata" in changed:
                self._track = parse_metadata(changed["Metadata"])
            if "Position" in changed:
                self._position_s = float(changed["Position"] or 0) / 1_000_000.0
        GLib.idle_add(self._apply_ui)

    def _poll(self) -> bool:
        if self._running and not self._updating_scale:
            position = self._get("Position")
            if position is not None:
                self._position_s = float(position) / 1_000_000.0
                self._apply_position()
        return True

    def _on_scale_changed(self, scale) -> None:
        if self._updating_scale or not self._running:
            return
        value = scale.get_value()
        if abs(value - self._position_s) > 2:
            self._call("SetPosition", GLib.Variant("(ox)", (self._track["track_id"], int(value * 1_000_000))))
            self._position_s = value
            self._apply_position()

    def _toggle_repeat(self, button) -> None:
        current = self._props.get("LoopStatus", "None")
        order = ["None", "Track", "Playlist"]
        nxt = order[(order.index(current) + 1) % len(order)] if current in order else "Playlist"
        self._conn_call_set("LoopStatus", GLib.Variant("s", nxt))
        button.set_active(nxt != "None")

    def _toggle_like(self, button) -> None:
        track_id = self._track.get("track_id")
        if not track_id:
            button.set_active(False)
            return
        if track_id in self._liked_tracks:
            self._liked_tracks.discard(track_id)
        else:
            self._liked_tracks.add(track_id)
        button.set_active(track_id in self._liked_tracks)

    def _conn_call_set(self, prop: str, value) -> None:
        if self._conn is None:
            return
        try:
            self._conn.call_sync(
                BUS_NAME, OBJECT_PATH, PROPS_IFACE, "Set",
                GLib.Variant("(ssv)", (PLAYER_IFACE, prop, value)), None,
                Gio.DBusCallFlags.NONE, -1, None,
            )
        except GLib.Error:
            pass

    def _apply_cover(self) -> None:
        art_url = self._track.get("art_url") or ""
        if not self._running or not art_url:
            self._set_cover_icon()
            return
        if art_url.startswith("file://"):
            path = urllib.parse.unquote(urllib.parse.urlparse(art_url).path)
            if os.path.isfile(path):
                self._set_cover_file(path)
            else:
                self._set_cover_icon()
            return
        if art_url.startswith(("http://", "https://")):
            threading.Thread(target=self._fetch_art, args=(art_url,), daemon=True).start()
            return
        self._set_cover_icon()

    def _fetch_art(self, url: str) -> None:
        try:
            cache_dir = os.path.join(GLib.get_user_cache_dir(), "debdash")
            os.makedirs(cache_dir, exist_ok=True)
            path = os.path.join(cache_dir, hashlib.md5(url.encode()).hexdigest() + ".jpg")
            if not os.path.isfile(path):
                req = urllib.request.Request(url, headers={"User-Agent": "debdash/0.1"})
                with urllib.request.urlopen(req, timeout=8) as resp, open(path, "wb") as f:
                    f.write(resp.read())
            GLib.idle_add(self._set_cover_file, path)
        except Exception:
            GLib.idle_add(self._set_cover_icon)

    def _set_cover_file(self, path: str) -> bool:
        self.cover_icon.set_from_file(path)
        self.cover_icon.set_pixel_size(160)
        return False

    def _set_cover_icon(self) -> bool:
        self.cover_icon.set_from_icon_name("audio-x-generic-symbolic")
        self.cover_icon.set_pixel_size(64)
        return False

    def _apply_ui(self) -> None:
        self._apply_cover()
        if not self._running:
            self.title_label.set_text("Spotify is not running")
            self.sub_label.set_text("Start Spotify to control it here")
            self.like_button.set_active(False)
            for b in (self.repeat_button, self.prev_button, self.play_button, self.next_button, self.like_button):
                b.set_sensitive(False)
            return
        for b in (self.repeat_button, self.prev_button, self.play_button, self.next_button, self.like_button):
            b.set_sensitive(True)
        playing = is_playing(self._props)
        self.play_button.set_icon_name("media-playback-pause-symbolic" if playing else "media-playback-start-symbolic")
        self.title_label.set_text(self._track["title"])
        sub = self._track["artist"]
        if self._track["album"]:
            sub += f" · {self._track['album']}"
        self.sub_label.set_text(sub)
        length_s = self._track["length_us"] / 1_000_000.0
        self.scale.get_adjustment().set_upper(max(length_s, 1.0))
        self.total_label.set_text(format_duration(length_s))
        repeat = self._props.get("LoopStatus", "None")
        self.repeat_button.set_active(repeat != "None")
        self.like_button.set_active(self._track.get("track_id") in self._liked_tracks)
        self._apply_position()

    def _apply_position(self) -> None:
        self._updating_scale = True
        try:
            self.scale.set_value(min(self._position_s, self.scale.get_adjustment().get_upper()))
        finally:
            self._updating_scale = False
        self.elapsed_label.set_text(format_duration(self._position_s))
