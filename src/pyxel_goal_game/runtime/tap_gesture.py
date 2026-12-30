from __future__ import annotations

from dataclasses import dataclass

DOUBLE_TAP_GAP_FRAMES = 20  # About 333 ms at the existing 60 FPS.
TAP_HOLD_FRAMES = 18
TAP_MOVE_LIMIT = 3  # Same threshold as the existing camera drag.


@dataclass
class DoubleTapGesture:
    press_frame: int | None = None
    press_position: tuple[int, int] = (0, 0)
    moved: bool = False
    previous_tap: tuple[int, int, int] | None = None

    def cancel(self) -> None:
        self.press_frame = None
        self.previous_tap = None
        self.moved = False

    def press(self, frame: int, x: int, y: int, *, eligible: bool) -> None:
        if not eligible:
            self.cancel()
            return
        self.press_frame = frame
        self.press_position = (x, y)
        self.moved = False

    def move(self, x: int, y: int) -> None:
        if self.press_frame is not None:
            sx, sy = self.press_position
            if abs(x - sx) + abs(y - sy) >= TAP_MOVE_LIMIT:
                self.moved = True
                self.previous_tap = None

    def release(self, frame: int, x: int, y: int, *, eligible: bool,
                dragged: bool, position_limit: int = 8) -> bool:
        self.move(x, y)
        if (self.press_frame is None or not eligible or dragged or self.moved
                or not 0 <= frame - self.press_frame <= TAP_HOLD_FRAMES):
            self.cancel()
            return False
        self.press_frame = None
        if self.previous_tap is not None:
            previous_frame, px, py = self.previous_tap
            if (0 < frame - previous_frame <= DOUBLE_TAP_GAP_FRAMES
                    and (x - px) ** 2 + (y - py) ** 2 <= position_limit ** 2):
                self.previous_tap = None  # Consume the pair; triple tap cannot toggle twice.
                return True
        self.previous_tap = (frame, x, y)
        return False
