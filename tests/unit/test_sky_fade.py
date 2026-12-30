import pytest

from pyxel_goal_game.camera3d import Vec3
from pyxel_goal_game.runtime.sky_fade import SkyFadeBand, clip_above
from pyxel_goal_game.scenery_presets import city_scenery
from pyxel_goal_game.screen_profiles import SCREEN_PROFILES


@pytest.mark.parametrize("profile", list(SCREEN_PROFILES.values()))
def test_city_fade_clearance_and_stable_density(profile):
    scene = city_scenery(profile)
    roof = scene.ordinary_roof_y
    assert roof is not None
    band = SkyFadeBand.above_roof(roof, profile.box_height)
    assert roof < band.cut < band.start
    assert band.cut < max(p.y for p in scene.all_points)
    phases = [i / 100 for i in range(100)]
    ys = (band.start + 1, band.start, (band.start + band.cut) / 2, band.cut)
    counts = [sum(y > band.floor(phase) for phase in phases) for y in ys]
    assert counts == [100, 100, 50, 0]


def test_high_speed_crossing_clips_tail_in_world_space():
    a, b = Vec3(0, 40, 0), Vec3(6, -160, 8)
    floor = -10
    seg = clip_above(a, b, floor)
    assert seg is not None
    assert seg == (a, Vec3(1.5, floor, 2))
    assert clip_above(b, a, floor) == tuple(reversed(seg))
    assert clip_above(b, Vec3(0, -20, 0), floor) is None
    assert clip_above(Vec3(0, floor, 0), Vec3(1, floor, 1), floor) is None


def test_shade_never_brightens_an_already_dark_particle():
    band = SkyFadeBand(0, 10)
    assert band.shade(4, 10, 9, 4) == 4
    assert band.shade(4, 5, 9, 4) == 4
    assert band.shade(10, 5, 9, 4) == 9
    assert band.shade(10, 1, 9, 4) == 4
