# ADR 0007: Remove burst-dependent city reflections

Status: implemented locally; no publication.

## Decision

The user rejected city/tower reflections after video review. Remove the whole
feature rather than retune it again. Keep the other accepted improvements:
shared projection coefficients and long-trail endpoints, static CITY dimming,
180-frame AUTO cadence, and bounded dense particle creation.

## Scope

- Remove burst light state, event hooks, masks, face metadata, camera-facing
  light filters, the city_lighting module, and directional-light-only tests.
- Restore original scenery geometry/data types. Move static CITY-only color
  mapping into city_style; no light influence can alter scenery colors.
- Keep the historical ADR 0006 clearly marked as rejected. Preserve saves,
  settings, audio, exports, public HTML, and Git history.

## Validation and viewing

369 tests and ruff pass in an isolated candidate. A regression renders identical
CITY command sequences before and after main, secondary, and delayed mini-bursts.
Grand Sphere remains the single-launch 192-particle large 3D sphere. Its original
seeded blue/gold/pink palettes and lifetime are unchanged. The viewing video uses
actual launch(), scheduled shell flight, burst, and fade at normal speed with
CITY and the observation box retained for scale; no product tuning for the video.
Real-time iPhone/Web performance is not measured by offscreen raster capture.
