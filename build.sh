#!/bin/sh
set -eu
cd "$(dirname "$0")"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
install -Dm644 core.py "$stage/usr/lib/windows-app-manager/core.py"
install -Dm644 LICENSE "$stage/usr/share/doc/windows-app-manager/copyright"
install -m644 targets.py location_dialog.py desktop_compat.py gui.py appearance.py isolation.py catalog.py workflow.py processes.py operations.py library_ui.py dependency_rules.py compatibility_profiles.py icons.py snapshot_ui.py snapshots.py graphics.py repair.py diagnostics.py archive_job.py maintenance.py "$stage/usr/lib/windows-app-manager/"
install -Dm644 windows-app-manager.desktop "$stage/usr/share/applications/windows-app-manager.desktop"
install -Dm644 icon.svg "$stage/usr/share/icons/hicolor/scalable/apps/windows-app-manager.svg"
install -Dm755 dolphin.desktop "$stage/usr/share/kio/servicemenus/windows-app-manager.desktop"
mkdir -p "$stage/usr/bin" "$stage/DEBIAN" dist
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 /usr/lib/windows-app-manager/gui.py "$@"' >"$stage/usr/bin/windows-app-manager"
chmod +x "$stage/usr/bin/windows-app-manager"
cat >"$stage/DEBIAN/control" <<META
Package: windows-app-manager
Version: 1.1.1
Architecture: amd64
Maintainer: Local Desktop <desktop@localhost>
Depends: python3, python3-pyqt6, wine, xdg-user-dirs, binutils, file, msitools, icoutils, python3-pefile, python3-psutil, winetricks
Description: Native personal Windows application library for KDE
META
dpkg-deb --root-owner-group --build "$stage" dist/windows-app-manager_1.1.1_amd64.deb
