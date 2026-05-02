#!/usr/bin/env bash
# Build an AppImage for Airletter.
#
# Strategy: bundle the system's python3 + PyGObject + GTK4 + libadwaita stack
# into AppDir/, then pack with appimagetool.
#
# Requirements on the build host (Fedora):
#   sudo dnf install python3 python3-gobject gtk4 libadwaita \
#       gobject-introspection glib2 cairo pango gdk-pixbuf2 \
#       hicolor-icon-theme adwaita-icon-theme rsync wget file
#
# This script is intentionally simple — it copies the host's runtime into the
# AppDir. For a reproducible build use a clean container (Ubuntu 22.04 is the
# common AppImage baseline).

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BUILD_DIR="${PROJECT_ROOT}/packaging/appimage/build"
APPDIR="${BUILD_DIR}/AppDir"
APP_ID="io.github.airletter.Airletter"
APP_NAME="Airletter"

rm -rf "${BUILD_DIR}"
mkdir -p "${APPDIR}/usr/bin" \
         "${APPDIR}/usr/lib" \
         "${APPDIR}/usr/share/applications" \
         "${APPDIR}/usr/share/metainfo" \
         "${APPDIR}/usr/share/icons/hicolor/scalable/apps" \
         "${APPDIR}/app"

echo ">> Installing Airletter into AppDir/app"
cp -r "${PROJECT_ROOT}/src/airletter" "${APPDIR}/app/"

echo ">> Copying desktop / metainfo"
cp "${PROJECT_ROOT}/data/${APP_ID}.desktop" "${APPDIR}/usr/share/applications/"
cp "${PROJECT_ROOT}/data/${APP_ID}.desktop" "${APPDIR}/${APP_ID}.desktop"
cp "${PROJECT_ROOT}/data/${APP_ID}.metainfo.xml" "${APPDIR}/usr/share/metainfo/" || true

# Placeholder icon — replace with a real one.
ICON_SVG="${APPDIR}/usr/share/icons/hicolor/scalable/apps/${APP_ID}.svg"
cat > "${ICON_SVG}" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#3584e4"/><path d="M12 22l20 14 20-14v22a4 4 0 0 1-4 4H16a4 4 0 0 1-4-4z" fill="#fff"/></svg>
SVG
cp "${ICON_SVG}" "${APPDIR}/${APP_ID}.svg"

echo ">> Bundling Python + GTK runtime from the host"
PYBIN="$(command -v python3)"
PYVER="$(${PYBIN} -c 'import sys;print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
cp "${PYBIN}" "${APPDIR}/usr/bin/python3"

# Pull libraries the python interpreter and GTK stack need.
mkdir -p "${APPDIR}/usr/lib/python${PYVER}"
rsync -a "/usr/lib/python${PYVER}/" "${APPDIR}/usr/lib/python${PYVER}/"
rsync -a "/usr/lib64/python${PYVER}/" "${APPDIR}/usr/lib/python${PYVER}/" 2>/dev/null || true

# GObject introspection typelibs.
mkdir -p "${APPDIR}/usr/lib/girepository-1.0"
rsync -a /usr/lib64/girepository-1.0/ "${APPDIR}/usr/lib/girepository-1.0/" 2>/dev/null || true
rsync -a /usr/lib/girepository-1.0/   "${APPDIR}/usr/lib/girepository-1.0/" 2>/dev/null || true

# Shared libraries used by GTK4 / libadwaita / PyGObject. We resolve via ldd.
copy_libs() {
    local target="$1"; shift
    for f in "$@"; do
        [ -e "$f" ] || continue
        ldd "$f" 2>/dev/null | awk '/=>/ {print $3}' | grep -E '^/' | sort -u | while read -r lib; do
            install -D "$lib" "${target}/$(basename "$lib")"
        done
    done
}

copy_libs "${APPDIR}/usr/lib" \
    "${APPDIR}/usr/bin/python3" \
    /usr/lib64/libgtk-4.so.* \
    /usr/lib64/libadwaita-1.so.* \
    /usr/lib64/libgirepository-1.0.so.* 2>/dev/null || true

# GSettings schemas (needed for GTK).
mkdir -p "${APPDIR}/usr/share/glib-2.0/schemas"
cp -r /usr/share/glib-2.0/schemas/* "${APPDIR}/usr/share/glib-2.0/schemas/" 2>/dev/null || true
glib-compile-schemas "${APPDIR}/usr/share/glib-2.0/schemas" || true

# Adwaita icon theme.
mkdir -p "${APPDIR}/usr/share/icons"
cp -r /usr/share/icons/Adwaita "${APPDIR}/usr/share/icons/" 2>/dev/null || true
cp -r /usr/share/icons/hicolor "${APPDIR}/usr/share/icons/" 2>/dev/null || true

echo ">> Installing AppRun"
install -m 0755 "${PROJECT_ROOT}/packaging/appimage/AppRun" "${APPDIR}/AppRun"

echo ">> Fetching appimagetool if missing"
TOOL="${BUILD_DIR}/appimagetool-x86_64.AppImage"
if [ ! -x "${TOOL}" ]; then
    wget -q -O "${TOOL}" \
        "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
    chmod +x "${TOOL}"
fi

echo ">> Building AppImage"
cd "${BUILD_DIR}"
ARCH=x86_64 "${TOOL}" --no-appstream "${APPDIR}" "${PROJECT_ROOT}/${APP_NAME}-x86_64.AppImage"

echo ">> Done: ${PROJECT_ROOT}/${APP_NAME}-x86_64.AppImage"
