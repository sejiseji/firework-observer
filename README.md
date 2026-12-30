# Firework Observer

[Play in the browser](https://sejiseji.github.io/firework-observer/) · [日本語](README.ja.md)

**GALA** (F): dense layered virtual fireworks and trailing sparks. **STAR** (J): choreographed low-to-high starmine show. Jan 1–10 JST only: a seasonal particle finale. Falling sparks fade above ordinary rooftops. Rust/WASM accelerates particle rasterization, with a Python fallback. [Details and verification](docs/GALA_STAR.md).


Japanese: [README.ja.md](README.ja.md)

A project template for semi-automatic Pyxel game development with Codex.

This repository is designed to make development stable by keeping the following information explicit:

- product goal
- non-goals
- architecture policy
- task queue
- acceptance criteria
- review checklist
- Codex handoff rules
- user feedback loop

## Quick start

```bash
uv sync
python main.py
uv run pytest
uv run ruff check .
python3 scripts/check_public_safety.py
```

Other supported launch paths:

```bash
python3 main.py
pyxel run main.py
.venv/bin/python main.py --profile iphone16_balanced
.venv/bin/python scripts/run_runtime_app.py --profile iphone16_balanced
```

`main.py` is the default public entrypoint. `scripts/run_runtime_app.py` remains an explicit runtime launcher for development, and `tools/preview_firework_box.py` remains the manual preview harness.

Before publishing, run `python3 scripts/check_public_safety.py`. Documentation and source files should use repository-relative paths such as `docs/...`, `src/...`, and `scripts/...`, not local machine paths.

Runtime audio is enabled by default. Press `M` to mute or restore all audio, including the quiet chord-harmony music-box BGM and restrained firework explosion SFX. The mobile panel can also turn only the BGM off while leaving explosion SFX enabled.
On iPhone, first confirm Silent Mode is off if audio is not heard.

A rare silent 3D wireframe UFO ambient flyby is enabled by default in the official runtime. UFOs use deterministic low, middle, or high pass heights. Press `U` to toggle it during review.

On PC, use `A` / `S` or the mouse wheel to zoom. Keyboard salvos use `1` for a single-shell loop, `2`-`5` for fixed-count loops, `0` for random-count loops, and `6` for the mirrored inward pair salvo: 10 horizontal launch positions fired as five left/right pairs from the outer edges toward the center. On touch devices, drag/flick the play field to rotate the camera. Double-tap near the same point in the observation field to PAUSE/RESUME; the always-visible PAUSE button beside MENU and keyboard P do the same. Single field taps have no action. UI taps, drags, multi-touch/pinch and long holds do not form a pause gesture. Paused fireworks stay still while camera controls and independent BGM controls remain available. Tap the top-right `MENU` button to open the mobile control panel; checkbox changes apply immediately behind the panel. The panel uses larger text, is kept short enough to leave part of the scene visible, and includes BGM-only toggle, CITY visibility plus a `HIDE` readability toggle for the nearest vertical edge of the enclosing box, salvo count selection, quick launch, a current-firework selector button, salvo start, and `ZOOM+` / `ZOOM-` buttons. Mobile `COUNT` cycles through `1`-`6` and `RND`; `6` starts the inward mirrored pair salvo, and `RND` can choose it. Mobile `RANDOM` randomizes only firework type and never changes the current `COUNT`; random launch count remains controlled by `COUNT RND`. The public Pyxel Web build disables Pyxel's default virtual gamepad so the in-app touch panel is the mobile control surface.

The current firework cycle includes Kiku, Sphere Bloom, Smile, Ring, Spiral, Willow, Long Willow, Peony, Multi-ring, Senrin, and Halo.
The mobile `MENU` firework selector can also choose Grand Sphere, a denser larger 3D spherical bloom that stays inside the observation box. Selecting Grand Sphere forces mobile `COUNT` back to `1`; moving `COUNT` away from `1` changes the selected firework back to the normal cycle so multi-shot salvos remain valid. Random single-shell launches can also rarely choose Grand Sphere, but multi-shot salvo selections do not. When Height is ON, scheduled burst heights choose one of three deterministic elevated levels.
Each firework kind has three deterministic per-burst color palette variants, selected from the launch seed.
Kiku, Sphere Bloom, Peony, and Multi-ring can occasionally produce small delayed mini-burst garnish near the main bloom.
Smile is a shaped face burst and does not use delayed mini-burst garnish so the eyes and mouth remain readable.
Long Willow uses sparse decaying long-branch trails while baseline Willow remains lighter.

If you do not use `uv`, install dependencies manually from `pyproject.toml`.

## Main idea

Codex should not be expected to infer the whole project direction from short prompts.

Instead:

1. Human defines the goal in `docs/product/` and `goals/`.
2. Codex reads `AGENTS.md`, `GOAL_STATE.md`, and related architecture docs.
3. Codex implements one small coherent task.
4. Tests and checklists validate the result.
5. User feedback is recorded and fed back into the next task.


## Initialize from a game brief

This template includes a hearing sheet and initialization script.

1. Read `docs/product/QUESTIONNAIRE.md`.
2. Copy `project_brief.example.json` to `project_brief.json`.
3. Fill what you can.
4. Run:

```bash
python scripts/init_from_brief.py project_brief.json --apply
```

5. Give Codex the first task from `goals/task_queue.json`.

See `PROJECT_INIT.md` for details.
