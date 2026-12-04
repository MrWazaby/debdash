#!/usr/bin/env bash
# Build a .deb package for DebDash. Usage: build-deb.sh [version]
# Version resolution: $1, else packaging/VERSION, else 0.1.0.
set -euo pipefail

VERSION="${1:-$(cat "$(dirname "$0")/VERSION" 2>/dev/null || echo 0.1.0)}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${2:-$ROOT/dist}"
STAGE="$(mktemp -d)/pkg"
trap 'rm -rf "$(dirname "$STAGE")"' EXIT

mkdir -p "$STAGE/DEBIAN" \
  "$STAGE/usr/bin" \
  "$STAGE/usr/lib/debdash" \
  "$STAGE/usr/share/debdash/themes" \
  "$STAGE/usr/share/applications" \
  "$STAGE/usr/share/glib-2.0/schemas" \
  "$STAGE/usr/share/icons/hicolor/scalable/apps" \
  "$OUT_DIR"

cp -r "$ROOT/debdash/." "$STAGE/usr/lib/debdash/"
find "$STAGE/usr/lib/debdash" -name '__pycache__' -type d -prune -exec rm -rf {} +
cp "$ROOT/data/themes/"*.css "$STAGE/usr/share/debdash/themes/"
cp "$ROOT/data/"*.desktop "$STAGE/usr/share/applications/"
cp "$ROOT/data/"*.gschema.xml "$STAGE/usr/share/glib-2.0/schemas/"
glib-compile-schemas "$STAGE/usr/share/glib-2.0/schemas"
cp "$ROOT/data/icons/hicolor/scalable/apps/"*.svg "$STAGE/usr/share/icons/hicolor/scalable/apps/"

cat > "$STAGE/usr/bin/debdash" <<'EOF'
#!/bin/sh
export PYTHONPATH="/usr/lib/debdash${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m debdash "$@"
EOF
chmod 755 "$STAGE/usr/bin/debdash"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: debdash
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Maintainer: MrWazaby
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, adwaita-icon-theme
Description: Fullscreen dashboard home screen for GNOME/Phosh tablets
 DebDash is a touch-first, fullscreen dashboard that acts as the home
 screen on Linux tablets running Phosh: hero clock, Open-Meteo weather,
 freedesktop notification list with dismiss/clear-all, and Spotify
 control over MPRIS. Six runtime-switchable CSS themes.
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if command -v glib-compile-schemas >/dev/null 2>&1; then
  glib-compile-schemas /usr/share/glib-2.0/schemas || true
fi
if command -v gtk4-update-icon-cache >/dev/null 2>&1; then
  gtk4-update-icon-cache -q /usr/share/icons/hicolor || true
fi
exit 0
EOF

cat > "$STAGE/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
if command -v glib-compile-schemas >/dev/null 2>&1; then
  glib-compile-schemas /usr/share/glib-2.0/schemas || true
fi
if command -v gtk4-update-icon-cache >/dev/null 2>&1; then
  gtk4-update-icon-cache -q /usr/share/icons/hicolor || true
fi
exit 0
EOF
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"

DEB="$OUT_DIR/debdash_${VERSION}_all.deb"
dpkg-deb --root-owner-group --build "$STAGE" "$DEB"
echo "Built $DEB"
