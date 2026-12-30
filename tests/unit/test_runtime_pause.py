from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from random import Random
from types import SimpleNamespace

import pytest

from pyxel_goal_game.camera3d import Camera3D
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime import app, input, render
from pyxel_goal_game.runtime.mobile_ui import menu_button_rect, panel_rect, pause_button_rect
from pyxel_goal_game.runtime.state import RuntimeShowState, RuntimeToggles
from pyxel_goal_game.runtime.ufo import initial_ufo_state
from pyxel_goal_game.screen_profiles import get_screen_profile


def make_app(kind=FireworkKind.KIKU):
    obj = app.RuntimeApp.__new__(app.RuntimeApp)
    obj.profile = get_screen_profile("iphone16_balanced")
    obj.state = RuntimeShowState(selected_firework_kind=kind,
                                 toggles=RuntimeToggles(ufo_enabled=False))
    obj.camera = Camera3D.from_profile(obj.profile)
    obj.ring_orientation_bank = build_ring_orientation_bank(seed=20260623, count=24)
    obj.preview_rng = Random(20260625)
    obj.particles, obj.glitter, obj.shells, obj.mini_bursts = [], [], [], []
    obj.last_launched_kind = kind
    obj.next_persistent_salvo_frame = 0
    obj.mobile_salvo_count_choice = 1
    obj.ufo_state = initial_ufo_state(enabled=False)
    obj.handle_runtime_input = lambda _: None
    obj.explosions = []
    obj.audio = SimpleNamespace(play_explosion=obj.explosions.append)
    obj.mobile_pointer_down = obj.mobile_dragging = obj.mobile_panel_open = False
    return obj


def snapshot(obj):
    return deepcopy((obj.particles, obj.glitter, obj.shells, obj.mini_bursts,
                     obj.state.seed_base, obj.next_persistent_salvo_frame))


def set_frame(monkeypatch, frame):
    monkeypatch.setattr(app, "pyxel", SimpleNamespace(frame_count=frame))


@pytest.mark.parametrize("kind", [FireworkKind.KIKU, FireworkKind.SENRIN,
                                  FireworkKind.LONG_WILLOW])
def test_long_pause_freezes_all_effects_but_camera_keeps_moving(monkeypatch, kind):
    obj = make_app(kind)
    set_frame(monkeypatch, 0)
    obj.start_inward_pair_salvo_loop()
    for frame in range(151):
        set_frame(monkeypatch, frame)
        obj.update()
    assert obj.particles and obj.shells
    obj.toggle_pause()
    frozen = snapshot(obj)
    sounds = obj.explosions.copy()
    yaw = obj.camera.yaw
    obj.camera.target_yaw += 1
    for frame in [151, 200, 10_000, 600_150]:
        set_frame(monkeypatch, frame)
        obj.update()
        assert obj.simulation_frame == 150
        assert snapshot(obj) == frozen
        assert obj.explosions == sounds
    assert obj.camera.yaw != yaw
    # A single resumption tick: no catch-up burst, no effect replay.
    obj.toggle_pause()
    obj.update()
    assert obj.simulation_frame == 150
    assert obj.explosions == sounds
    set_frame(monkeypatch, 600_151)
    assert obj.simulation_frame == 151


@pytest.mark.parametrize("mode", ["auto", "pair", "fixed", "random"])
def test_pause_resume_matches_uninterrupted_salvo_timeline(monkeypatch, mode):
    def start(obj):
        set_frame(monkeypatch, 0)
        if mode == "auto":
            obj.mobile_salvo_count_choice = 5
            obj.state = replace(obj.state, toggles=replace(obj.state.toggles, auto_launch=True))
        elif mode == "pair":
            obj.start_inward_pair_salvo_loop()
        elif mode == "fixed":
            obj.start_fixed_salvo_loop(5)
        else:
            obj.start_random_salvo_loop()

    baseline = make_app()
    start(baseline)
    expected = []
    for frame in range(400):
        set_frame(monkeypatch, frame)
        baseline.update()
        expected.append(snapshot(baseline))
    paused = make_app()
    start(paused)
    for frame in range(400):
        set_frame(monkeypatch, frame if frame < 110 else frame + 60_000)
        if frame == 110:
            set_frame(monkeypatch, 110)
            paused.toggle_pause()
            frozen = snapshot(paused)
            for wall in (110, 111, 6000, 60_110):
                set_frame(monkeypatch, wall)
                paused.update()
                assert snapshot(paused) == frozen
            paused.toggle_pause()
        paused.update()
        assert paused.simulation_frame == frame
        assert snapshot(paused) == expected[frame]
    assert len(paused.explosions) == len(baseline.explosions)


def test_paused_manual_launch_and_salvo_are_rejected_without_seed_or_mode_changes(monkeypatch):
    obj = make_app(FireworkKind.GRAND_SPHERE)
    set_frame(monkeypatch, 70)
    obj.toggle_pause()
    before = obj.state
    obj.launch()
    obj.start_fixed_salvo_loop(5)
    obj.start_random_salvo_loop()
    obj.start_inward_pair_salvo_loop()
    obj.start_mobile_salvo_loop()
    obj.schedule_salvo(5)
    obj.schedule_inward_pair_salvo()
    obj.schedule_random_count_salvo()
    assert obj.state == before
    assert not obj.shells


def pointer_stub(x, y, *, pressed=False, held=False):
    return SimpleNamespace(frame_count=100, MOUSE_BUTTON_LEFT=0, mouse_x=x, mouse_y=y,
                           btnp=lambda _: pressed, btn=lambda _: held)


def test_repeated_taps_toggle_once_per_press_and_leave_camera_drag_available(monkeypatch):
    obj = make_app()
    set_frame(monkeypatch, 100)
    rect = pause_button_rect(obj.profile.width)
    for turn in range(10):
        monkeypatch.setattr(input, "pyxel", pointer_stub(rect.x + 2, rect.y + 2,
                                                        pressed=True, held=True))
        input.handle_mobile_input(obj)
        assert obj.paused == (turn % 2 == 0)
        for _ in range(3):
            monkeypatch.setattr(input, "pyxel", pointer_stub(rect.x + 2, rect.y + 2, held=True))
            input.handle_mobile_input(obj)
            assert obj.paused == (turn % 2 == 0)
        assert not obj.mobile_pointer_down
    obj.toggle_pause()
    for x, y, pressed in [(80, 150, True), (105, 164, False)]:
        monkeypatch.setattr(input, "pyxel", pointer_stub(x, y, pressed=pressed, held=True))
        input.handle_mobile_input(obj)
    assert obj.mobile_dragging
    assert obj.camera.target_yaw != obj.camera.yaw
    assert obj.camera.target_pitch != obj.camera.pitch


def test_paused_render_keeps_shell_position_and_trail_phase(monkeypatch):
    obj = make_app(FireworkKind.LONG_WILLOW)
    set_frame(monkeypatch, 0)
    obj.start_inward_pair_salvo_loop()
    for frame in range(151):
        set_frame(monkeypatch, frame)
        obj.update()
    obj.toggle_pause()
    renderer = render.RuntimeRenderer(obj)
    calls = []
    def draw(wall):
        set_frame(monkeypatch, wall)
        monkeypatch.setattr(render, "pyxel", SimpleNamespace(frame_count=wall,
                            line=lambda *args: calls.append(("line", args)),
                            pset=lambda *args: calls.append(("pset", args))))
        calls.clear()
        renderer.draw_firework_shells()
        renderer.draw_particles()
        renderer.draw_glitter()
        return calls.copy()
    assert draw(150) == draw(100_000)


@pytest.mark.parametrize("name", ["classic", "iphone16_balanced", "iphone16_large"])
def test_pause_touch_target_fits_screen_and_is_outside_menu_and_panel(name):
    profile = get_screen_profile(name)
    pause = pause_button_rect(profile.width)
    menu = menu_button_rect(profile.width)
    panel = panel_rect(profile.width, profile.height)
    assert pause.width >= 44 and pause.height >= 20
    assert 0 <= pause.x < pause.x + pause.width <= menu.x <= profile.width
    assert 0 <= pause.y < pause.y + pause.height <= panel.y <= profile.height


def test_pause_does_not_restart_bgm_and_independent_audio_controls_still_work(monkeypatch):
    obj = make_app()
    calls = []
    obj.audio = SimpleNamespace(set_bgm_enabled=lambda value: calls.append(("bgm", value)),
                                set_enabled=lambda value: calls.append(("audio", value)))
    set_frame(monkeypatch, 20)
    obj.toggle_pause()
    obj.toggle_bgm()
    obj.toggle_audio()
    set_frame(monkeypatch, 2000)
    obj.toggle_pause()
    assert calls == [("bgm", False), ("audio", False)]


def test_auto_does_not_repeat_already_processed_boundary_on_resume(monkeypatch):
    obj = make_app()
    obj.state = replace(obj.state, toggles=replace(obj.state.toggles, auto_launch=True))
    set_frame(monkeypatch, 180)
    obj.update()
    frozen = snapshot(obj)
    obj.toggle_pause()
    set_frame(monkeypatch, 60_180)
    obj.toggle_pause()
    obj.update()
    assert obj.state.seed_base == frozen[4]
    assert len(obj.shells) == len(frozen[2])


def test_keyboard_pause_blocks_same_frame_launch_and_keeps_zoom_and_arrows(monkeypatch):
    obj = make_app()
    set_frame(monkeypatch, 100)
    native = input.pyxel
    names = [name for name in dir(native) if name.startswith("KEY_")]
    constants = {name: getattr(native, name) for name in names}
    constants.update(frame_count=100, MOUSE_BUTTON_LEFT=0, MOUSE_WHEEL_Y=1, mouse_x=0, mouse_y=0)
    pressed = {native.KEY_P, native.KEY_Z, native.KEY_3}
    held = {native.KEY_RIGHT, native.KEY_A}
    monkeypatch.setattr(input, "pyxel", SimpleNamespace(**constants,
                        btnp=lambda key: key in pressed, btn=lambda key: key in held,
                        btnv=lambda _: 0))
    input.handle_runtime_input(obj)
    assert obj.paused and not obj.shells and obj.state.seed_base == 0
    assert obj.camera.target_yaw > obj.camera.yaw
    assert obj.camera.target_zoom > obj.camera.zoom


def test_hud_and_pause_header_do_not_overlap(monkeypatch):
    obj = make_app()
    obj.debug = False
    obj.scenery = obj.load_scenery()
    labels = []
    monkeypatch.setattr(render, "pyxel", SimpleNamespace(
                        text=lambda x, y, label, color: labels.append((x, y, label))))
    render.RuntimeRenderer(obj).draw_hud()
    assert labels and all(y >= 28 for _, y, _ in labels)
