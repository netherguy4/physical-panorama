# KDE Plasma panel widget

Plasma 6 frontend for the installed `~/.local/bin/physical-panorama` CLI, with the same controls as the [COSMIC applet](../cosmic/README.md):

- a desk view: your monitors at their physical sizes and positions, each showing its crop (hover one for connector and diagonal);
- the current image title and how many images fit these monitors;
- **Previous** / **Pause** or **Start** / **Next**;
- **Group** and **Interval** (5, 15, 30, 60 minutes plus the configured value);
- **Show on Login Screen…** until `physical-panorama login-screen` has been set up (asks for the administrator password once).

On the panel icon, middle-click switches to the next panorama; the mouse wheel goes back or forward. Notches while an image renders are ignored.

Every action runs `physical-panorama <action>` and then `physical-panorama status --json`, one command at a time, with 120 s and 10 s deadlines. Status is read at startup and every 5 s while the popup is open. Strings are English with a Russian translation (`po/ru.po`).

## Install

Needs `kpackagetool6` and `msgfmt` (gettext). From a checkout:

```sh
plasma/install.sh
```

It compiles the translation and installs or upgrades the package in `~/.local/share/plasma/plasmoids/`. Then right-click the panel → **Add or Manage Widgets** → **Physical Panorama**. After an upgrade, restart Plasma (`systemctl --user restart plasma-plasmashell`) or log out to load the new QML.
