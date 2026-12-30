from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from pyxel_goal_game.runtime.mobile_ui import (
    gala_button_rect,
    pause_button_rect,
    starmine_button_rect,
)
from pyxel_goal_game.runtime.new_year import NewYearBurst, glyph_points, is_new_year_window
from pyxel_goal_game.runtime.starmine import STARMINE_REPEAT_FRAMES, build_starmine_cues
from pyxel_goal_game.screen_profiles import SCREEN_PROFILES


@pytest.mark.parametrize("year", [2027, 2028, 2035])
def test_jst_window_exact_annual_boundaries(year):
    utc = UTC
    assert not is_new_year_window(datetime(year - 1, 12, 31, 14, 59, 59, tzinfo=utc))
    assert is_new_year_window(datetime(year - 1, 12, 31, 15, 0, 0, tzinfo=utc))
    assert is_new_year_window(datetime(year, 1, 10, 14, 59, 59, tzinfo=utc))
    assert not is_new_year_window(datetime(year, 1, 10, 15, 0, 0, tzinfo=utc))
    assert not is_new_year_window(datetime(year, 12, 31, 14, 59, 59, tzinfo=utc))


def test_starmine_seeded_virtual_cues_and_clear_controls():
    for profile in SCREEN_PROFILES.values():
        a = build_starmine_cues(profile, 7)
        assert a == build_starmine_cues(profile, 7)
        assert len(a) == 22
        assert len(set(c.seed for c in a)) == len(a)
        assert all(
            c.launch_offset >= 0 and c.launch_offset + c.flight_frames < STARMINE_REPEAT_FRAMES
            for c in a
        )
        for cue in a:
            p = cue.burst_origin
            assert abs(p.x) < profile.box_width / 2
            assert abs(p.y) < profile.box_height / 2
            assert abs(p.z) < profile.box_depth / 2
        assert (
            gala_button_rect(profile.width).x + gala_button_rect(profile.width).width
            <= starmine_button_rect(profile.width).x
        )
        assert (
            starmine_button_rect(profile.width).x + starmine_button_rect(profile.width).width
            <= pause_button_rect(profile.width).x
        )


def test_particle_greeting_budget_and_fade():
    b = NewYearBurst(0, 2)
    assert b.particle_count == len(glyph_points())
    profile = SCREEN_PROFILES["iphone16_balanced"]
    camera = SimpleNamespace(yaw=0.5, pitch=0.2)
    assert len(b.sparks(profile, camera, 46)) == b.particle_count
    assert 0 < len(b.sparks(profile, camera, 130)) < b.particle_count
    assert not b.sparks(profile, camera, 154)
