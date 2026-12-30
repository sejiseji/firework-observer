# ADR 0010 — Optional festival particle density and raster sharing
- Status: candidate, not published
- Change: move only particle projection/depth sort/trails/raster into one Rust call; seeded physics and original control/audio remain in Python.
- GALA is opt-in; available Rust backend expands the bounded profile cap 4x. Additional layers retain the parent primary and share its seed and palette; secondary blooms use the existing simulation clock. Smile composition remains unchanged.
- Missing or failed Rust module falls back to Python and original cap. Existing frame-by-frame drawing remains the reference.
- Rokuto §§1–4: change density and temporal layering / keep pause, camera, original input and audio, deterministic primary / compare actual frames, ABBA CPU time, capacity, and playback.
- This is local Mac CPU and desktop browser evidence; no real iPhone FPS guarantee or GPU claim.

- CITY fade: the greatest y of the actual ordinary building geometry (tower ignored) plus 3% of box height (min 2) is the lower visibility plane, with a 12% height (min 6) fade band above. Stable spawn-derived phase thins density, shade darkens lower fragments, trails/accent clip in world space; residual glitter follows same threshold. Hidden CITY retains original visibility.
