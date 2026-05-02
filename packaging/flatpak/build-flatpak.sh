#!/usr/bin/env bash
# Build & install Airletter as a Flatpak (user scope).
#
# Requirements (Fedora):
#   sudo dnf install flatpak flatpak-builder
#   flatpak remote-add --if-not-exists --user flathub \
#       https://flathub.org/repo/flathub.flatpakrepo
#   flatpak install --user flathub org.gnome.Platform//47 org.gnome.Sdk//47

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MANIFEST="${HERE}/io.github.airletter.Airletter.yml"
BUILD_DIR="${HERE}/build"
STATE_DIR="${HERE}/.flatpak-builder"

flatpak-builder \
    --user --install --force-clean \
    --state-dir="${STATE_DIR}" \
    "${BUILD_DIR}" "${MANIFEST}"

echo
echo ">> Installed. Run with:"
echo "   flatpak run io.github.airletter.Airletter"
