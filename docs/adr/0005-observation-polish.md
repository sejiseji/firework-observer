# ADR 0005: Small observation polish without new controls

Status: implemented locally; human and real-device review pending.
Burst-dependent city lighting was withdrawn at user request; see ADR 0007.

## Baseline and scope

Baseline: public Web commit `26b61fff8a35a6ad8bf884c98ca3a35dd60fb612`.
The deployed HTML and its 61 Python files matched the local source before this work.
Do not publish or rebuild existing public artifacts as part of this task.
No scenery variants, new settings, dependencies, save changes, or audio changes.

## Decisions

- Cache camera rotation coefficients by current yaw/pitch. Direct camera mutations
  invalidate the cache. Preserve floating-point operation order and depth guard.
- Share projected endpoints inside each long particle trail; retain segment order,
  sparse segment selection, colors, and history length.
- Dim CITY only. Most bright outlines use color 1 and most bright windows/signs
  use color 5, with a deterministic minority retaining their original color.
  Keep all geometry, fireworks, other scenery, and global palette unchanged.
- AUTO repeats every 180 frames instead of 120. Manual launch and persistent
  salvo repeat/intra-salvo intervals remain unchanged.
- CITY dimming is static. Burst-dependent reflections were removed after user
  review; main, mini, and secondary bursts do not change scenery colors.
- Each scheduled multi-shot shell receives at most profile.max_particles divided
  by its schedule's slot count. Select evenly spaced indexes from the full seeded
  spawn specifications before constructing ActiveParticle objects. Preserve RNG
  draws, selected palettes, retained particle velocities, and single Grand Sphere.
- Allocate the remaining capacity proportionally across mini-bursts or secondary
  bursts due within the same frame. Preserve the existing hard cap as a fallback.
  This reduces active-object allocations; full seed specifications are still
  generated to preserve deterministic identity. It is not an object pool.

## Evidence and tradeoffs

A headless 1,200-frame simulation uses actual scheduling, shell flight, primary,
secondary, mini-burst, lifetime, and cap behavior. Balanced Long Willow inward
pair active allocations fell from 4,800 to 3,000 and cap discards from 1,800 to 0.
Balanced Senrin fixed-five allocations fell from 8,935 to 7,322 and discards from
3,134 to 165. Primary/garnish overlap can still hit the fallback cap.
Reducing density changes the complete burst signature, but retained particles
keep their original seeded properties. Mirrored pair origins, wave order, palette
coherence, and equal primary budgets are preserved; secondary counts can differ
with timing and remaining capacity. Review Smile, Ring, Multi-ring, and Senrin
silhouettes on real devices before approving a release.

Native Pyxel.Image offscreen captures render actual draw primitives without
Pyxel.init(), a window, audio, or user input. They are not real-time native/Web
frame pacing measurements. A particle-only stub comparison retained exact call
counts and measured Long Willow five at 11.328 ms before / 8.776 ms after;
this is CPU comparison evidence, not an FPS guarantee.

## Validation and follow-up

Full existing tests plus regression tests cover cached projection equality,
long-trail drawing order/color, CITY-only changes, bounded pulses, deterministic
budget selection, unchanged Grand Sphere, AUTO cadence, and manual response.
Review the comparison imagery and 18-second silent H.264 4:2:0 MP4, then check
Safari/iPhone frame pacing, touch response, visual density, and comfort.
