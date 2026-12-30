# Firework Observer — GALA Rust trial

This release extends the original Firework Observer 26b61ff with optional GALA and STAR modes, city fade and Rust/WASM.

## Play

- Open [the public web page](https://sejiseji.github.io/firework-observer/) or `index.html` in a browser; if local file restrictions prevent startup, run `python3 -m http.server 8000` in this folder and open the same filename at localhost:8000 (Pyxel Web still loads its existing CDN runtime; the Rust WASM is embedded).
- On Mac with Python 3.12 and Pyxel installed: `python main.py`.
- Tap **GALA** in the upper left, or press **F**. Gold means ON.
- The normal controls, launch kinds, AUTO, salvo, pause/double tap, camera orbit and original audio path remain unchanged. No new music.
- With CITY visible, descending heads, trails and residual glitter thin and fade in world space above ordinary building rooftops (landmark tower deliberately ignored); hidden/empty city leaves the original unrestricted sky path. Upward shell flight remains unchanged.
- **STAR** or J starts a 22-cue starmine show, looped every 660 simulation frames: low opening flowers, mirrored midlevel pairs, broad canopy and falling willow finale. While STAR is ON, existing AUTO/COUNT timers wait; manual launch/camera/pause remain; OFF removes only unlaunched STAR cues. GALA is independently selectable.
- **STAR+** is displayed only Jan 1–10 inclusive, Japan Standard Time (UTC+9), every year. The finale forms 198 original world-space camera-facing particles spelling HAPPY NEW / YEAR !; N can trigger separately in the same window. Date gate checked at both spawn and draw. No system clock change was made.
- GALA keeps the same primary shape, then adds differently paced concentric petals, fading gold strands and deterministic delayed miniature blooms. Smile remains untouched so its face reads clearly. Existing seed determines every addition.
- Without Rust the original Python renderer is used; GALA then stays at the original profile particle budget (600 on balanced). Native/WASM supports up to 2,400 on balanced. The GALA toggle starts OFF.
- `FIREWORK_FORCE_PYTHON=1 python main.py` disables the native layer for comparisons.

## Performance and scope

Only the high-volume projection, stable depth ordering, trail color/selection, clipping and pixel raster are offloaded to Rust. Seeded particle physics, shell scheduling, audio, screen composition and existing controls remain in Python. Each frame uses one native call and one Pyxel image blit. The native path writes directly to a Pyxel Image buffer. The browser path writes to a WASM buffer, converts its palette pixels in one Image.set call, then blits. Missing/failed modules return safely to Python.

M4 Pro Mac, Pyxel 2.9.6, 236x512 real Pyxel Image CPU drawing; 64 matched frames per workload, ABBA order; median, inclusive of native packing/raster/blit, excluding other scene layers:

| Workload | Python | Rust |
|---|---:|---:|
| Mixed 600 | 0.818ms | 0.330ms |
| Long trails 600 | 7.179ms | 0.754ms |
| Long trails 2,400 | 29.987ms | 2.902ms |

The final 512 timing frames match byte-for-byte (same unrestricted/no-city particle layer). A separate 588-frame native comparison across all 12 types, three profiles and extreme camera angles matched 96,536,272 pixels. 24 WASM/reference fixtures matched 2,899,968 pixels. CITY fade: see the final parity logs. Balanced ordinary roof max -85.8; fade starts -46.8, complete at -78.0 (7.8 above ordinary roofs; tallest landmark -49.4 deliberately ignored). Synthetic high-speed crossing clipped every segment; wholly below-band heads/trail/accent/glitter draw zero. See validation/sky_fade_parity.py and validation/sky-fade-parity.log.

Full actual RuntimeApp update + render replay (separate normal and GALA workloads): Grand Sphere peak 192→1,310 particles, full CPU-draw median 1.566→2.056ms; Long Willow 96→480, full-draw 2.742→2.264ms; multi-ring 160→834, full-draw 1.425→1.627ms. In the existing inward-pair sequence (10 shells), peak count was 532→1,819 with full-draw medians 1.432→1.448ms; pause kept particles frozen while the camera still moved. See validation/show-replay.json and validation/finale.json (pre-fade performance); validation/roof-fade-replay.json shows corrected falls. STAR replay peaks at 2,136 total particles; actual Mac full CPU draw median 2.044ms / p95 3.846ms, with seasonal text appearing on injected valid date only. See validation/starmine-replay.json. Results are one Mac CPU measurement, not a GPU/FPS/iPhone guarantee. Browser Chrome test showed the embedded WASM used in actual game; actual iPhone speed not yet measured.

## Rebuild and tests

Install Rust (stable) and the wasm32-unknown-unknown target when needed. Run `bash native/build_rust.sh`. The WASM module is supplied. Local native fallback is Python unless built; native binaries are deliberately not committed. No new Python package dependencies.

Run `python -m pytest -q -k 'not tracked_tree_has_no_local_machine_references'`. The complete test suite runs in the public Git checkout. All other 414 tests, including GALA, ordinary-roof fade, starmine and JST date-boundary assertions, passed. See validation/final-tests.log.
Run `PYTHONPATH=src python validation/compare_raster.py`, `PYTHONPATH=src python validation/all_shapes_parity.py`, and `node validation/wasm_parity.mjs` for numeric/actual raster checks. Run `PYTHONPATH=src python validation/sky_fade_parity.py` and `node validation/wasm_parity.mjs validation/wasm-fade-fixture/` for the fade-specific verification. Run `python scripts/build_web_release.py --output validation/fireworks-gala.html` to repackage the candidate (requires Pyxel CLI). The public entrypoint is index.html.
