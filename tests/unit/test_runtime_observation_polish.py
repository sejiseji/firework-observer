from __future__ import annotations

import math
from dataclasses import replace
from types import SimpleNamespace

from pyxel_goal_game.camera3d import Camera3D, ProjectedPoint, Vec3
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime import app, render
from pyxel_goal_game.runtime.effects import build_active_particles_for_burst
from pyxel_goal_game.runtime.particle_budget import allocate_particle_budgets, budget_indexes
from pyxel_goal_game.runtime.state import RuntimeShowState
from pyxel_goal_game.runtime.ufo import initial_ufo_state
from pyxel_goal_game.scenery_presets import SceneryKind, SceneryLine, SceneryPreset, city_scenery
from pyxel_goal_game.screen_profiles import IPHONE16_BALANCED_PROFILE


def reference_project(camera: Camera3D, point: Vec3) -> ProjectedPoint:
    cy, sy = math.cos(camera.yaw), math.sin(camera.yaw)
    cp, sp = math.cos(camera.pitch), math.sin(camera.pitch)
    rx = point.x * cy - point.z * sy
    rz = point.x * sy + point.z * cy
    ry = point.y * cp - rz * sp
    rz2 = point.y * sp + rz * cp
    depth = max(1.0, rz2 + camera.camera_distance)
    scale = camera.focal / depth * camera.zoom
    return ProjectedPoint(camera.width // 2 + rx * scale, camera.height // 2 - ry * scale, depth)


def test_rotation_cache_matches_original_and_tracks_direct_camera_changes(monkeypatch) -> None:
    camera = Camera3D()
    calls = []
    original_cos = math.cos
    monkeypatch.setattr(math, "cos", lambda angle: (calls.append(angle), original_cos(angle))[1])
    for yaw, pitch, zoom in ((0.6, 0.3, 1), (-1.2, 0.7, 2), (0, 0, 0.5)):
        camera.yaw, camera.pitch, camera.zoom = yaw, pitch, zoom
        expected = [reference_project(camera, Vec3(i, i / 3, -i)) for i in range(-20, 20)]
        calls.clear()
        actual = [camera.project(Vec3(i, i / 3, -i)) for i in range(-20, 20)]
        assert actual == expected
        assert len(calls) == 2


def test_long_trail_sharing_keeps_exact_line_order_and_colors(monkeypatch) -> None:
    particles = build_active_particles_for_burst(
        firework_kind=FireworkKind.LONG_WILLOW, origin=Vec3(0, 18, 0), seed=1,
        orientation_bank=build_ring_orientation_bank(seed=20260623),
    )
    particle = next(p for p in particles if p.trail_history_frames)
    for _ in range(40):
        particle.step()
    camera = Camera3D.from_profile(IPHONE16_BALANCED_PROFILE)
    expected = []
    for i in range(len(particle.trail_history) - 1):
        if particle.should_draw_long_trail_segment(i, len(particle.trail_history) - 1):
            a, b = (camera.project(particle.trail_history[j]) for j in (i, i + 1))
            expected.append((a.sx, a.sy, b.sx, b.sy,
                             particle.long_trail_segment_color(i, len(particle.trail_history) - 1)))
    actual = []
    monkeypatch.setattr(render, "pyxel", SimpleNamespace(line=lambda *args: actual.append(args)))
    renderer = render.RuntimeRenderer(SimpleNamespace(camera=camera))
    renderer.draw_long_particle_trail(particle)
    assert actual == expected


def test_city_only_changes_color_and_keeps_some_bright_windows(monkeypatch) -> None:
    scenery = city_scenery(IPHONE16_BALANCED_PROFILE)
    camera = Camera3D.from_profile(IPHONE16_BALANCED_PROFILE)
    calls = []
    monkeypatch.setattr(render, "pyxel", SimpleNamespace(frame_count=0,
                                                       line=lambda *args: calls.append(args)))
    fake = SimpleNamespace(camera=camera, scenery=scenery, state=RuntimeShowState(),
                           )
    renderer = render.RuntimeRenderer(fake)
    renderer.draw_scenery_phase("back")
    assert len(calls) == len(scenery.lines)
    for line, call in zip(scenery.lines, calls, strict=True):
        a, b = camera.project(line.start), camera.project(line.end)
        assert call[:4] == (a.sx, a.sy, b.sx, b.sy)
    assert 0 < sum(call[4] in (7, 10) for call in calls) < sum(
        line.color in (7, 10) for line in scenery.lines)
    fake.scenery = SceneryPreset(kind=SceneryKind.MOUNTAINS, label="test",
                                lines=(SceneryLine(Vec3(0, 0, 0), Vec3(1, 1, 1), 7),))
    calls.clear()
    renderer.draw_scenery_phase("back")
    assert calls[0][-1] == 7


def test_budget_preserves_seeded_samples_and_single_grand_sphere() -> None:
    kwargs = dict(firework_kind=FireworkKind.RING, origin=Vec3(0, 18, 0), seed=4,
                  orientation_bank=build_ring_orientation_bank(seed=20260623))
    full = build_active_particles_for_burst(**kwargs)
    limited = build_active_particles_for_burst(**kwargs, particle_budget=60)
    assert len(limited) == 60
    assert limited == tuple(full[i] for i in budget_indexes(len(full), 60))
    assert limited == build_active_particles_for_burst(**kwargs, particle_budget=60)
    kwargs["firework_kind"] = FireworkKind.GRAND_SPHERE
    assert build_active_particles_for_burst(**kwargs) == build_active_particles_for_burst(
        **kwargs, particle_budget=600)
    assert allocate_particle_budgets((14, 14), 10) == (5, 5)
    assert allocate_particle_budgets((8, 14, 11), 20) == (5, 8, 7)
    assert sum(allocate_particle_budgets((8, 14, 11), 20)) == 20
    assert allocate_particle_budgets((8, 14), 0) == (0, 0)


def test_auto_only_uses_180_frames_and_manual_launch_stays_immediate(monkeypatch) -> None:
    calls = []
    fake = app.RuntimeApp.__new__(app.RuntimeApp)
    fake.state = RuntimeShowState()
    fake.state = replace(fake.state, toggles=replace(fake.state.toggles, auto_launch=True))
    fake.camera = Camera3D()
    fake.profile = IPHONE16_BALANCED_PROFILE
    fake.particles = []
    fake.glitter = []
    fake.handle_runtime_input = lambda _: None
    fake.schedule_mobile_auto_launch = lambda: calls.append("auto")
    fake.schedule_persistent_salvo_if_needed = lambda: None
    fake.update_ufo = lambda: None
    fake.update_shells = lambda: None
    fake.launch_due_mini_bursts = lambda: None
    fake.launch_secondary_bursts = lambda: None
    fake.ufo_state = initial_ufo_state(enabled=False)
    for frame in (119, 120, 179, 180):
        monkeypatch.setattr(app, "pyxel", SimpleNamespace(frame_count=frame))
        fake.update()
    assert calls == ["auto"]
    # The direct launch entry point still schedules at the current frame.
    fake.profile = IPHONE16_BALANCED_PROFILE
    fake.last_launched_kind = FireworkKind.KIKU
    schedules = []
    fake.schedule_runtime_launches = schedules.append
    monkeypatch.setattr(app, "pyxel", SimpleNamespace(frame_count=181))
    fake.launch()
    assert schedules[0].start_frame == 181
    assert schedules[0].slots[0].frame_offset == 0


def test_pair_shells_share_primary_budget_and_secondary_children_keep_the_cap() -> None:
    from random import Random

    fake = app.RuntimeApp.__new__(app.RuntimeApp)
    fake.profile = IPHONE16_BALANCED_PROFILE
    fake.state = RuntimeShowState(selected_firework_kind=FireworkKind.RING)
    fake.last_launched_kind = FireworkKind.RING
    fake.preview_rng = Random(20260625)
    fake.shells = []
    original_pyxel = app.pyxel
    try:
        app.pyxel = SimpleNamespace(frame_count=0)
        fake.schedule_inward_pair_salvo()
    finally:
        app.pyxel = original_pyxel
    assert len(fake.shells) == 10
    assert {shell.particle_budget for shell in fake.shells} == {60}
    for left, right in zip(fake.shells[::2], fake.shells[1::2], strict=True):
        assert left.launch_frame == right.launch_frame
        assert left.launch_position.x == -right.launch_position.x

    fake.profile = replace(IPHONE16_BALANCED_PROFILE, max_particles=50)
    fake.particles = list(build_active_particles_for_burst(
        firework_kind=FireworkKind.SENRIN, origin=Vec3(0, 0, 0), seed=1,
        orientation_bank=build_ring_orientation_bank(seed=20260623),
    ))
    for particle in fake.particles:
        if particle.secondary_burst is not None:
            particle.life = particle.max_life - particle.secondary_burst.delay_frames
    fake.launch_secondary_bursts()
    assert len(fake.particles) == 50
    assert all(p.secondary_triggered for p in fake.particles if p.secondary_burst is not None)


def test_city_dimming_is_static_through_main_and_child_bursts(monkeypatch) -> None:
    from pyxel_goal_game.runtime.effects import build_delayed_mini_burst_garnish

    fake = app.RuntimeApp.__new__(app.RuntimeApp)
    fake.profile = IPHONE16_BALANCED_PROFILE
    fake.scenery = city_scenery(fake.profile)
    fake.camera = Camera3D.from_profile(fake.profile)
    fake.state = RuntimeShowState()
    fake.ring_orientation_bank = build_ring_orientation_bank(seed=20260623)
    fake.particles, fake.glitter, fake.mini_bursts = [], [], []
    fake.audio = SimpleNamespace(play_explosion=lambda _: None)
    calls = []
    monkeypatch.setattr(render, "pyxel", SimpleNamespace(frame_count=100,
                                                       line=lambda *args: calls.append(args)))
    renderer = render.RuntimeRenderer(fake)
    renderer.draw_scenery_phase("back")
    quiet_city = calls.copy()
    monkeypatch.setattr(app, "pyxel", SimpleNamespace(frame_count=100))
    fake.launch_burst(firework_kind=FireworkKind.SENRIN, origin=Vec3(35, 30, 0), seed=1)
    for particle in fake.particles:
        if particle.secondary_burst is not None:
            particle.life = particle.max_life - particle.secondary_burst.delay_frames
    fake.launch_secondary_bursts()
    for seed in range(30):
        fake.mini_bursts = list(build_delayed_mini_burst_garnish(
            firework_kind=FireworkKind.KIKU, origin=Vec3(-35, 30, 0),
            burst_frame=0, seed=seed,
        ))
        if fake.mini_bursts:
            break
    assert fake.mini_bursts
    fake.launch_due_mini_bursts()
    calls.clear()
    renderer.draw_scenery_phase("back")
    assert calls == quiet_city
