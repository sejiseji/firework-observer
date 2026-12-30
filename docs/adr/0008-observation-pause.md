# ADR 0008: Pause fireworks while retaining camera observation

Status: implemented locally; not published.

## Decision

Add one runtime state flag and a firework simulation clock computed from the
Pyxel clock minus accumulated paused intervals. Freeze the clock immediately
on PAUSE and subtract the complete interval on RESUME. Keep the existing
per-frame input, camera smoothing, rendering and ambient clock. Firework
schedulers and shell/trail drawing use the same simulation frame.

PAUSE/RESUME is a 64x20 internal-pixel touch target beside MENU, available with
its panel open or closed; the small HUD moves below that header. Keyboard P
is an equivalent shortcut. Existing launch/salvo entry points reject actions
while paused without advancing seeds or changing salvo mode. Panel launch
buttons dim while paused. Configuration and BGM/audio controls remain usable.

## Sound and scope

Pause does not stop/restart music or replay explosions. Existing sound finishes
normally; explosion cooldown remains in real runtime frames. Ambient stars/UFO
and auto camera motion retain their existing real-time behavior. Shared
projections, static CITY dimming, 180-frame AUTO and particle budgets are
preserved. Dynamic city reflections remain removed. No dependencies, saved
settings, public HTML, commit, push or publication changes.

## Validation

386 tests and Ruff pass in the isolated candidate. Compare paused and uninterrupted 400-frame AUTO/fixed/random/inward shows,
including reserved shells and delayed/secondary effects. Test repeated taps,
held touch, drag/keyboard/zoom, long pauses, disabled manual launching, fixed
trail render phase, BGM independence and boundary AUTO deduplication. Native
Pyxel.Image offscreen capture uses actual mobile input for pause, drag and
resume, plus explanatory video-only captions. It does not establish Web or
real-device frame pacing. scripts/capture_smoke.py is only a note-writing
placeholder; native raster/decode checks provide the visual evidence instead.
