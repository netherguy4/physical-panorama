---
name: Physical Panorama Plasma Applet
description: Native Plasma 6 panel controls for physically aligned panoramic wallpapers, with a desk view of the monitors at real scale.
colors:
  monitor-bezel: "#16181a"
  unlit-panel: "#2a2e32"
  on-panel: "#ffffff"
rounded:
  bezel: "3px"
spacing:
  bezel: "2px"
  status-gap: "4px"
  action-gap: "4px"
  section-gap: "8px"
  popup-width: "396px"
  popup-min-width: "324px"
  desk-max-height: "162px"
components:
  monitor-frame:
    backgroundColor: "{colors.monitor-bezel}"
    rounded: "{rounded.bezel}"
    padding: "{spacing.bezel}"
  unlit-monitor:
    backgroundColor: "{colors.unlit-panel}"
    textColor: "{colors.on-panel}"
  monitor-caption:
    backgroundColor: "{colors.monitor-bezel}"
    textColor: "{colors.on-panel}"
---
# Design System: Physical Panorama Plasma Applet

## Overview
**Creative North Star: "Native Plasma control over a scale model of the desk"**
A native Plasma 6 plasmoid for physical-panorama. Everything except the desk view comes from the running Plasma theme: Plasma Components, Kirigami headings, inline messages, placeholder messages, Breeze-family icons and the configured interface font. The one app-owned surface is the desk view, which draws each monitor at its physical size and position with the crop it is actually showing, so the image visibly continues across bezels.
**Key Characteristics:**
- Native theme roles, fonts, icon names and spacing units everywhere except the desk view.
- Desk view first, status second, transport third, configuration last.
- Explicit loading, busy, empty, first-read error and action error states, each with its own native component.

## Colors
Popup chrome uses live Kirigami/Plasma theme roles; light (Breeze default) and dark palettes both come from the theme. The desk view alone carries fixed colors: the monitor frame and caption backing (`monitor-bezel`, caption at 80% alpha), the unlit panel (`unlit-panel`), and white panel text (`on-panel`, 70% alpha on unlit panels, full on captions).
**The Native Authority Rule.** Theme roles stay live; screenshot colors are evidence of a fixture, not fixed app tokens.
**The Real Hardware Rule.** Desk-view colors depict physical monitors, which have dark frames whatever the desktop theme; they never follow the theme and never leak into popup chrome.

## Typography
The configured Plasma interface font is inherited; no sizes are fixed by the app. Roles in use: `Kirigami.Heading` level 4, type Primary, for the panorama title (wraps, elides after two lines; "No panorama applied" or "Untitled image" when absent); `Kirigami.Theme.smallFont` at 0.7 opacity for the eligible-image count and the two-minute busy note; `smallFont` for unlit-panel connector names and hover captions; default label font for form labels, buttons and messages. Form labels end with a colon and are right-aligned against their combo boxes.

## Layout
The full representation is a shrink-height column, preferred width 22 grid units and minimum 18 (`popup-width`, `popup-min-width` at the default 18 px grid unit), separated by `Kirigami.Units.largeSpacing` (`section-gap`). Order: loading indicator or first-read error placeholder, desk view, title/count stack (`smallSpacing`, `status-gap`), Previous / Pause-or-Start / Next with equal widths (`smallSpacing`, `action-gap`), busy note, error or empty inline message, separator, two-column Group/Interval form (`largeSpacing` columns, `smallSpacing` rows), then the flat login-screen button aligned left. The desk view fits the monitor canvas into the full width and at most 9 grid units tall (`desk-max-height`), centered, with a 2 px bezel margin. Spacing is always named Kirigami units; the px values above are their default-scale equivalents. No breakpoints exist.

## Elevation & Depth
Flat. The popup shell, its margins and shadow belong to Plasma; the app adds no shadow. Depth in the desk view is conveyed by the dark bezel ring around each panel and by opacity: the arrangement dims to 0.55 under a centered BusyIndicator while work runs (`longDuration`, OutCubic), and the compact icon dims to 0.5 under its own BusyIndicator. A new crop keeps the old one visible until it has decoded, then fades in over `veryLongDuration`, OutCubic. Hover captions fade over `shortDuration`.

## Shapes
Native buttons, combo boxes, messages and the popup keep theme radii. In the desk view, monitor frames use a 3 px radius around a square-cornered panel inset by the 2 px bezel; crops fill the panel with aspect-crop. Hover captions use `Kirigami.Units.cornerRadius`. The panel icon is a 22x22 monochrome mask (two framed screens on stands with a shared mountain line clipped to the screens), recolored by the theme text color and the highlight color on hover.

## Components
**Compact icon.** Kirigami.Icon mask of `panorama.svg`; left click or Space/Enter/Return/Select toggles the popup; middle click and one wheel notch step forward/back (notches during work are dropped). Focusable, exposed as a button whose name and description are the tooltip text. Tooltip: current title or app name, then the slideshow mode and the scroll/middle-click hint.
**Desk view.** One delegate per monitor from a count model, so delegates and crossfades survive status polls; unchanged status lines are ignored. Unlit panels show the connector name; lit panels show the crop and, on hover, a caption "connector, diagonal″" clamped to the panel width. Each monitor is an accessible graphic with the same name.
**Transport.** Plasma Components buttons with media icons and labels; disabled while work runs. Previous follows history; Next and Start need eligible images; Pause stays available for an active slideshow over an empty group.
**Group and Interval.** Plasma ComboBoxes; groups list counts and always include the current group; intervals offer 5/15/30/60 minutes plus the configured value. Choices queue in FIFO order.
**Feedback.** Loading: centered BusyIndicator. First read failed: PlaceholderMessage with `dialog-error`, the reason and a Retry action. Later failures: Error InlineMessage prefixed "The change was not applied" or "Could not read panorama status", with Retry for the failed action or the read; background reads keep an action error until Retry or another action. Empty group: Information InlineMessage telling the user to choose another group. Status polls every 5 s only while expanded.
**Login screen.** Flat button "Show on Login Screen…" with `system-lock-screen`, shown only when the login screen does not yet use the panorama; its tooltip warns about the one-time administrator password.

## Do's and Don'ts
- Do use Kirigami units, theme fonts and theme icon names for all popup chrome.
- Do keep Repeater delegates stable across polls so crossfades are not restarted.
- Do preserve action errors across automatic status refreshes until retry or another action.
- Do translate every visible string through i18n/i18nc/i18np with a context for short labels.
- Don't apply theme colors to the desk view or desk-view colors to popup chrome.
- Don't freeze theme colors, fonts, radii or spacing into app-specific replacements.
- Don't treat headless fixtures as proof of live panel popup integration.
Verification: headless renders in an isolated nested `kwin_wayland --virtual` with `plasmawindowed` (no popup margins; the 500x500 window makes vertical spread an artifact), Russian translation loaded from the package, in light (Breeze default) and dark (owner's kdeglobals) themes. States covered: single-monitor real status; three-monitor desk view with a continuous image across seams; empty group (unlit panels, information message, disabled transport); first-read error placeholder with Retry; login-screen button visible when `login_screen` is false; panel icon mask recolor with textColor and highlightColor at 22/32/64 px. Unverified: live panel popup sizing and margins, hover caption, busy dim and BusyIndicator, crossfade on change, wheel and middle click on the panel icon, keyboard focus on the compact icon, and the pkexec dialog from the login-screen button. A finish review ran and its fixes are in the shipped code: stable count-model delegates with unchanged-status dedupe so crossfades survive 5 s polls; Primary heading; caption without repeated group or mode; PlaceholderMessage error; localized action/read error prefix; keyboard access on the compact icon; caption width clamp; icon shifted 1 px down; right-aligned colon form labels.
