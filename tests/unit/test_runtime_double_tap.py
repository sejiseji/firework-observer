from __future__ import annotations

from types import SimpleNamespace

import pytest

from pyxel_goal_game.camera3d import Camera3D
from pyxel_goal_game.runtime import app, input, web_touch
from pyxel_goal_game.runtime.mobile_ui import (
    launch_button_rect,
    menu_button_rect,
    panel_rect,
    pause_button_rect,
)
from pyxel_goal_game.runtime.state import RuntimeShowState
from pyxel_goal_game.runtime.tap_gesture import DoubleTapGesture
from pyxel_goal_game.screen_profiles import get_screen_profile


def runtime():
    obj = app.RuntimeApp.__new__(app.RuntimeApp)
    obj.profile = get_screen_profile("iphone16_balanced")
    obj.state = RuntimeShowState()
    obj.camera = Camera3D.from_profile(obj.profile)
    obj.mobile_pointer_down = obj.mobile_dragging = obj.mobile_panel_open = False
    return obj


def pointer(monkeypatch, obj, frame, x=80, y=240, *, press=False, held=False,
            touches=0, generation=0):
    monkeypatch.setattr(app, "pyxel", SimpleNamespace(frame_count=frame))
    monkeypatch.setattr(input, "pyxel", SimpleNamespace(frame_count=frame,
                        MOUSE_BUTTON_LEFT=0, mouse_x=x, mouse_y=y,
                        btnp=lambda _: press, btn=lambda _: held))
    monkeypatch.setattr(input, "web_touch_state", lambda: (touches, generation))
    input.handle_mobile_input(obj)


def tap(monkeypatch, obj, frame, x=80, y=240, *, generation=0):
    pointer(monkeypatch, obj, frame, x, y, press=True, held=True, generation=generation)
    pointer(monkeypatch, obj, frame + 1, x, y, generation=generation)


def test_single_tap_has_no_action_double_tap_pauses_and_resumes_after_long_wait(monkeypatch):
    obj = runtime()
    tap(monkeypatch, obj, 100)
    assert not obj.paused and obj.state.seed_base == 0
    tap(monkeypatch, obj, 109)
    assert obj.paused and obj.simulation_frame == 110
    tap(monkeypatch, obj, 60_110)
    assert obj.paused
    tap(monkeypatch, obj, 60_120)
    assert not obj.paused and obj.simulation_frame == 110
    monkeypatch.setattr(app, "pyxel", SimpleNamespace(frame_count=60_122))
    assert obj.simulation_frame == 111


@pytest.mark.parametrize("gap,x,y", [(22, 80, 240), (8, 95, 240), (8, 80, 255)])
def test_slow_or_distant_taps_do_not_toggle(monkeypatch, gap, x, y):
    obj = runtime()
    tap(monkeypatch, obj, 100)
    tap(monkeypatch, obj, 100 + gap, x, y)
    assert not obj.paused


def test_triple_tap_consumes_only_one_pair(monkeypatch):
    obj = runtime()
    for frame in (100, 107, 114):
        tap(monkeypatch, obj, frame)
    assert obj.paused


def test_drag_out_and_back_then_tap_does_not_pause(monkeypatch):
    obj = runtime()
    tap(monkeypatch, obj, 100)
    pointer(monkeypatch, obj, 106, press=True, held=True)
    pointer(monkeypatch, obj, 107, 95, 240, held=True)
    pointer(monkeypatch, obj, 108, 80, 240, held=True)
    pointer(monkeypatch, obj, 109)
    tap(monkeypatch, obj, 113)
    assert not obj.paused
    assert obj.mobile_tap_gesture.previous_tap == (114, 80, 240)


def test_hold_and_release_is_not_a_tap(monkeypatch):
    obj = runtime()
    pointer(monkeypatch, obj, 100, press=True, held=True)
    pointer(monkeypatch, obj, 130)
    tap(monkeypatch, obj, 136)
    assert not obj.paused


@pytest.mark.parametrize("button", [menu_button_rect, pause_button_rect])
def test_ui_repeated_taps_do_not_enter_observation_pair(monkeypatch, button):
    obj = runtime()
    tap(monkeypatch, obj, 100)
    rect = button(obj.profile.width)
    tap(monkeypatch, obj, 105, rect.x + 2, rect.y + 2)
    tap(monkeypatch, obj, 110, rect.x + 2, rect.y + 2)
    assert not obj.paused and not obj.mobile_panel_open
    tap(monkeypatch, obj, 115)
    assert not obj.paused


def test_panel_launch_clicks_keep_existing_actions_without_pause(monkeypatch):
    obj = runtime()
    obj.mobile_panel_open = True
    launches = []
    obj.launch = lambda: launches.append(1)
    rect = launch_button_rect(panel_rect(obj.profile.width, obj.profile.height))
    tap(monkeypatch, obj, 100, rect.x + 2, rect.y + 2)
    tap(monkeypatch, obj, 106, rect.x + 2, rect.y + 2)
    assert launches == [1, 1] and not obj.paused


def test_open_panel_and_hud_taps_are_not_observation_gestures(monkeypatch):
    obj = runtime()
    for frame in (100, 106):
        tap(monkeypatch, obj, frame, 70, 40)
    assert not obj.paused
    obj.mobile_panel_open = True
    for frame in (110, 116):
        tap(monkeypatch, obj, frame, 2, 460)
    assert not obj.paused


@pytest.mark.parametrize("sample_between_frames", [False, True])
def test_pinch_invalidates_pair_and_waits_for_all_fingers_to_lift(monkeypatch,
                                                               sample_between_frames):
    obj = runtime()
    tap(monkeypatch, obj, 100)
    if sample_between_frames:
        # JS generation survives even if two-finger touch ended before this frame.
        pointer(monkeypatch, obj, 105, generation=1)
    else:
        pointer(monkeypatch, obj, 105, press=True, held=True, touches=2, generation=1)
        pointer(monkeypatch, obj, 106, held=True, touches=1, generation=1)
        assert obj.mobile_touch_blocked
        pointer(monkeypatch, obj, 107, generation=1)
    tap(monkeypatch, obj, 112, generation=1)
    assert not obj.paused
    tap(monkeypatch, obj, 120, generation=1)
    assert obj.paused


def test_cancelled_touch_invalidates_pending_tap(monkeypatch):
    obj = runtime()
    tap(monkeypatch, obj, 100)
    pointer(monkeypatch, obj, 104, generation=1)
    tap(monkeypatch, obj, 110, generation=1)
    assert not obj.paused


def test_stray_release_and_duplicate_release_are_ignored():
    gesture = DoubleTapGesture()
    assert not gesture.release(1, 80, 240, eligible=True, dragged=False)
    gesture.press(2, 80, 240, eligible=True)
    assert not gesture.release(3, 80, 240, eligible=True, dragged=False)
    assert not gesture.release(4, 80, 240, eligible=True, dragged=False)
    assert gesture.previous_tap is None


def test_web_guard_is_native_noop_and_installs_once_on_wasm(monkeypatch):
    import sys

    monkeypatch.setattr(web_touch.sys, "platform", "darwin")
    assert web_touch.web_touch_state() == (0, 0)
    calls = []
    state = SimpleNamespace(count=2, generation=3)
    js = SimpleNamespace(eval=calls.append,
                         window=SimpleNamespace(__fireworkObserverTouchGuard=state))
    monkeypatch.setitem(sys.modules, "js", js)
    monkeypatch.setattr(web_touch.sys, "platform", "emscripten")
    monkeypatch.setattr(web_touch, "_web_state", None)
    assert web_touch.web_touch_state() == (2, 3)
    state.count = 0
    assert web_touch.web_touch_state() == (0, 3)
    assert len(calls) == 1
