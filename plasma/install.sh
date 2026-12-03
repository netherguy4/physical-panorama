#!/bin/sh
# Installs or upgrades the plasmoid for the current user, with its Russian translation.
set -eu
cd "$(dirname "$0")"
id=io.github.netherguy4.PhysicalPanorama.Applet
locale=package/contents/locale/ru/LC_MESSAGES
mkdir -p "$locale"
msgfmt --check -o "$locale/plasma_applet_$id.mo" po/ru.po
if kpackagetool6 -t Plasma/Applet -s "$id" >/dev/null 2>&1; then
    kpackagetool6 -t Plasma/Applet -u package
else
    kpackagetool6 -t Plasma/Applet -i package
fi
