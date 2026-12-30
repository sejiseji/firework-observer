from types import SimpleNamespace

from pyxel_goal_game.camera3d import Vec3
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime.app import RuntimeApp
from pyxel_goal_game.runtime.effects import build_active_particles_for_burst
from pyxel_goal_game.runtime.gala import build_gala_children, expand_gala_particles
from pyxel_goal_game.runtime.mobile_ui import gala_button_rect, menu_button_rect, pause_button_rect
from pyxel_goal_game.screen_profiles import IPHONE16_BALANCED_PROFILE


def test_gala_layers_and_bounds():
    bank = build_ring_orientation_bank(seed=20260623)
    for kind in FireworkKind:
        base = build_active_particles_for_burst(
            firework_kind=kind, origin=Vec3(0, 8, 0), seed=7, orientation_bank=bank
        )
        more = expand_gala_particles(base, kind=kind, seed=11, budget=600)
        assert more[: len(base)] == base
        assert more == expand_gala_particles(base, kind=kind, seed=11, budget=600)
        assert len(more) <= 600
        assert all(p.trail_history == [] for p in more[len(base) :])
        if kind is FireworkKind.SMILE:
            assert more == base
        else:
            assert len(more) > len(base)
        children = build_gala_children(
            kind=kind,
            origin=Vec3(45, 100, 45),
            frame=100,
            seed=7,
            half_width=60,
            half_height=130,
            half_depth=60,
            budget=300,
        )
        assert sum(c.spec.particle_count for c in children) <= 300
        for c in children:
            assert abs(c.origin.x) <= 60 and abs(c.origin.y) <= 130 and abs(c.origin.z) <= 60
            assert c.trigger_frame > 100


def test_gala_budget_disables_safely_without_rust():
    a = RuntimeApp.__new__(RuntimeApp)
    a.profile = IPHONE16_BALANCED_PROFILE
    a.renderer = SimpleNamespace(rust_particles=SimpleNamespace(backend="native"))
    assert a.particle_limit == 600
    a.toggle_gala()
    assert a.particle_limit == 2400
    a.renderer.rust_particles.backend = "python"
    assert a.particle_limit == 600
    a.toggle_gala()
    assert a.particle_limit == 600


def test_gala_button_never_overlaps_existing_controls():
    for w in (236, 256, 393):
        g = gala_button_rect(w)
        assert g.x + g.width <= pause_button_rect(w).x
        assert g.x + g.width <= menu_button_rect(w).x
