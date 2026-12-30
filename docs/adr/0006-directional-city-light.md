# ADR 0006: Local source-facing wireframe reflections

Status: rejected after user review; removed from the product (ADR 0007).
This document records the discarded local experiment, not current runtime behavior.
Supersedes the tower-only lighting decision in ADR 0005. Other polish is unchanged.

## Geometry and event boundary

Building cuboid outlines and tower corner/ring outlines carry their adjacent
outward face normals. Existing vertices, edge order, counts, and base colors are
unchanged. Tower cross braces, center mast, windows/signs, and the ferris wheel
have no receiving-face metadata, so no arbitrary whole-object illumination.
Tower normals approximate its tapered structure using axis-facing adjacent
surfaces; no new mesh or geometry framework is introduced.

On an accepted main burst, compute one immutable pulse from its world origin.
Apply a horizontal footprint of 0.35 times the smaller box width/depth and a
3D distance cutoff of 0.95 times box height. Calculate cosine-facing and distance
attenuation only for tagged edges. Reject shared edges adjacent to a clearly
source-away face (cosine below -0.06); retain only source-facing normals above
0.08. Reject strength below 0.07 and retain at most the strongest 40 local edges.
No particles are inspected by this calculation.

At draw time, inspect only that capped mask, including view-facing checks using
the camera's world position. Camera rotation changes which reflected faces are
visible; it never changes the stored light source or rebuilds the event mask.
Base CITY dimming and the firework/global palettes remain unchanged.

## Pulse behavior and limitations

The pulse is bounded to 8 frames. Weaker edges return to their quiet color
sooner (duration 3 + ceil(strength * 10), capped at 8). Reflections use subdued
existing color 5 rather than white, with no new global palette entries.
The 12-frame cooldown freezes the first accepted pulse origin; nearby main
bursts neither add nor extend it. Secondary and mini-bursts never trigger it.
Scenery cycling clears the mask.

This is an edge-midpoint, face-normal approximation, not physical light transport.
It has no building-to-building occlusion, cast shadows, ray tracing, exact tower
surface normals, or partial-line clipping. Above-roof sources may illuminate roof
edges; some grazing shared edges are intentionally tolerated. A simultaneous
salvo uses its first accepted main burst as the local source, not multiple lights.

## Validation

374 tests and ruff pass in an isolated copy. Direction, distance, shared/back
edges, camera filtering, short decay, cooldown-origin freezing, child exclusion,
local edge limits, and preserved line coordinates/order are covered.
Four world sources (left/right/front/rear) with camera rotation were rasterized
using actual Pyxel.Image primitives without a window or audio. In 480 frames,
64 pulse frames changed and 416 non-pulse frames were byte-identical to the
previous local implementation. Fireworks and other four polish changes remain
unchanged.

Balanced-profile medians: main burst event 0.3334 -> 0.6098 ms; city raster
1.2404 -> 1.2400 ms; 698 lines unchanged. These are isolated CPU/native-image
comparisons, not Web/iPhone frame pacing or FPS guarantees.
A 16-second silent H.264 Main 8-bit 4:2:0 faststart comparison shows the four
sources at half simulation speed for inspection. No public artifacts rebuilt.
