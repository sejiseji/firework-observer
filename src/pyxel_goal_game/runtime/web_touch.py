from __future__ import annotations

import sys
from typing import Any

_web_state: Any = None

# No PAUSE handler here. SDL/Pyxel remains the single gesture input path.
# Keep a generation counter so even a complete pinch between frames invalidates taps.
WEB_TOUCH_GUARD_SCRIPT = """
(() => {
  if (window.__fireworkObserverTouchGuard) return;
  const state = {count: 0, generation: 0, lastTouch: -Infinity};
  window.__fireworkObserverTouchGuard = state;
  const observe = event => {
    state.count = event.touches.length;
    state.lastTouch = performance.now();
    if (state.count > 1 || event.type === 'touchcancel') state.generation++;
  };
  for (const type of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) {
    document.addEventListener(type, observe, {capture: true, passive: true});
  }
  // SDL generates mouse input internally from touch. Discard the browser's
  // subsequent compatibility mouse events, which would represent the same touch.
  for (const type of ['mousedown', 'mouseup', 'click', 'dblclick']) {
    document.addEventListener(type, event => {
      if (event.target?.tagName === 'CANVAS' &&
          (event.sourceCapabilities?.firesTouchEvents ||
           performance.now() - state.lastTouch < 500)) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    }, {capture: true, passive: false});
  }
})();
"""


def web_touch_state() -> tuple[int, int]:
    if sys.platform != "emscripten":
        return (0, 0)
    global _web_state
    if _web_state is None:
        import js

        js.eval(WEB_TOUCH_GUARD_SCRIPT)
        _web_state = js.window.__fireworkObserverTouchGuard
    return (int(_web_state.count), int(_web_state.generation))
