# ADR 0009: Double tap the observation field to pause/resume

Status: implemented locally; not published.

## Existing input and decision

Observation single tap previously had no action; drag/flick adjusts camera yaw
and pitch. Zoom uses A/S, mouse wheel, or MENU ZOOM+/ZOOM-. No double-tap action
or in-game pinch zoom existed. Keep those mappings and add one double-tap
recognizer on the existing Pyxel mouse-compatible path. It calls toggle_pause,
sharing the established freeze/resume clock and state with PAUSE and P.

Detect two completed short taps (up to 18 real runtime frames held; at most 20
frames between releases, about 333 ms at 60 FPS), within 8 balanced-profile
internal pixels (scaled with profile width). Any movement reaching the existing
3-pixel Manhattan drag threshold cancels the pair, including an out-and-back
drag. Consume successful pairs so a third tap cannot immediately reverse pause.
Use real runtime time, not the frozen firework clock, so resume remains usable.

Only MENU-closed field coordinates below the HUD are eligible. Buttons, panel,
HUD, slow/long/distant taps, multi-touch and cancellation clear pending taps.
Do not defer or alter existing UI single-tap behavior or camera dragging.

## Web path

The pinned Pyxel 2.9.6 launcher suppresses browser pinch/double-tap page zoom;
its SDL input adapter exposes mouse events, not touch-count events. A small
WASM-only document observer records touch count and a cancellation generation.
The generation survives a full pinch between updates. It never toggles pause.
The Python recognizer remains the only gesture detector. Browser compatibility
mouse events after a canvas touch are suppressed to avoid processing the same
touch twice; regular native and desktop mouse input remains available.

Official sources reviewed:
- https://github.com/kitao/pyxel/blob/v2.9.6/wasm/pyxel.js
- https://github.com/kitao/pyxel/blob/v2.9.6/crates/pyxel-core/src/platform/sdl2/poll_events.rs

## Validation and scope

402 tests and Ruff pass. Nine actual-WASM touch checks pass with no browser
exceptions. Pure gesture and adapter tests cover single/double/triple taps, slow and distant
taps, holds, out-and-back dragging, UI button/panel repetition, pinch/cancel,
WASM observer lifecycle, paused recovery and no catch-up. Existing pause/show
regressions remain active. Local Web verification uses an isolated headless
Chrome profile and actual Pyxel WASM with CDP touch emulation; it does not replace
physical iPhone/Safari testing. Public HTML, saved settings, dependencies and Git
history remain untouched. No commit, push or publication.
