# Product

<!-- impeccable:product-schema 1 -->

## Platform

native-desktop (Linux: COSMIC panel applet in Rust/libcosmic, KDE Plasma 6 plasmoid in QML). Not web; no iOS/Android.

## Users

The owner and other Linux desktop users with several monitors of different sizes, resolutions and scaling, on COSMIC or KDE Plasma 6. They glance at the panel to see which panorama is showing, skip or go back, pause or resume the slideshow, and pick an image group.

## Product Purpose

Span one wide image across all monitors at true physical scale, so lines continue straight across bezels. Success: the picture lines up on the desk, survives hotplug, login and lock/login screens, and needs no resident process.

## Positioning

Physical layout from EDID millimetres instead of logical pixels; native-resolution crops per monitor from one shared image coordinate system.

## Operating Context

- The CLI `physical-panorama` (installed at `~/.local/bin/physical-panorama`) does all work; panel frontends only run its commands and read `status --json`.
- Actions can take up to two minutes when crops must be rendered.
- Images come from `~/Pictures/Panoramas`; first-level subfolders are groups.

## Capabilities and Constraints

- Commands: next, previous, static (pause), slideshow (start, interval), configure group/interval, login-screen (Plasma, admin password once).
- An image is offered only if it fits the current monitor layout; the shown one is cropped, never swapped, on layout changes.
- Plasma frontend: English source strings with a Russian translation. COSMIC frontend: Russian only.

## Brand Commitments

Frontends follow the desktop's own theme, fonts and icons; no independent brand palette or display face (see `cosmic/DESIGN.md`).

## Evidence on Hand

Real panoramas live in the user's Pictures folder; no screenshots, testimonials or benchmarks are bundled.

## Product Principles

- Status first, actions second, configuration last.
- Every state is explicit: loading, busy (with the two-minute expectation), empty layout, error with retry.
- Native over custom: theme roles stay live.
- Show physical truth: monitors appear at their real sizes and positions.
