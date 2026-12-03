# KDE Plasma panel widget

Plasma 6 frontend for the installed `~/.local/bin/physical-panorama` CLI:

- a desk view: your monitors at their physical sizes and positions, each showing its crop (hover one for connector and diagonal);
- the current image title and how many images fit these monitors;
- **Previous** / **Pause** or **Start** / **Next**;
- **Group** and **Interval** (5, 15, 30, 60 minutes plus the configured value);
- **Calibrate Monitors…** for wallpaper alignment;
- **Show on Login Screen…** until `physical-panorama login-screen` has been set up (asks for the administrator password once).

On the panel icon, middle-click switches to the next panorama; the mouse wheel goes back or forward. Notches while an image renders are ignored.

Calibration reads the connected monitors from KScreen. Drag the monitors on the diagram or enter their left and top positions in a shared coordinate system. Enter the width and height of the visible panel in its current orientation, in millimetres. **Apply** saves the arrangement and re-fits the current wallpaper. **Use Detected Layout** removes the manual calibration for the connected monitors. Plasma’s pointer and window layout keeps using System Settings.

The widget runs CLI commands one at a time. Status is read at startup and every 5 s while the popup is open. Strings are English with a Russian translation (`po/ru.po`).

## Install

Needs `kpackagetool6` and `msgfmt` (gettext). From a checkout:

```sh
plasma/install.sh
```

It compiles the translation and installs or upgrades the package in `~/.local/share/plasma/plasmoids/`. Then right-click the panel → **Add or Manage Widgets** → **Physical Panorama**. After an upgrade, restart Plasma (`systemctl --user restart plasma-plasmashell`) or log out to load the new QML.
