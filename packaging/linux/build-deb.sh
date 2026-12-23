#!/bin/sh
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
archive="$here/ING-Portable.zip"
printf '%s  %s\n' d42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c "$archive" | sha256sum -c -
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT HUP INT TERM
mkdir -p "$root/pkg/DEBIAN" "$root/pkg/usr/bin" "$root/pkg/usr/share/uniqueoss-ing" "$root/pkg/usr/share/doc/uniqueoss-ing"
unzip -q "$archive" -d "$root/upstream"
install -m 644 "$root/upstream/ing.pyz" "$root/pkg/usr/share/uniqueoss-ing/ing.pyz"
install -m 755 "$here/ing-launcher" "$root/pkg/usr/bin/ing"
install -m 644 "$root/upstream/LICENSE" "$root/pkg/usr/share/doc/uniqueoss-ing/copyright"
install -m 644 "$root/upstream/README.md" "$root/upstream/QUALIFICATION.md" "$root/upstream/SECURITY.md" "$root/pkg/usr/share/doc/uniqueoss-ing/"
cp -R "$root/upstream/examples" "$root/pkg/usr/share/doc/uniqueoss-ing/"
chmod -R u=rwX,go=rX "$root/pkg"
cat > "$root/pkg/DEBIAN/control" <<'EOF'
Package: uniqueoss-ing
Version: 0.1.2-1
Architecture: all
Maintainer: UniqueOSS <contact@uniqueoss.com>
Section: devel
Priority: optional
Depends: python3 (>= 3.10)
Recommends: python3-tk
Homepage: https://github.com/uniqueopensource/ING
Description: Local requirement graphs and change-impact planning
 ING identifies which declared local work can be reused, redone, or reviewed
 after requirements or inputs change. Its optional graphical interface requires
 Tkinter and a display. No runtime network account or service is needed.
EOF
export SOURCE_DATE_EPOCH=1798029840
find "$root/pkg" -exec touch -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group --build "$root/pkg" "$here/uniqueoss-ing_0.1.2-1_all.deb"
