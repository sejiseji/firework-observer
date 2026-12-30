"""Seasonal virtual particle lettering, date-gated in Japan Standard Time."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from functools import lru_cache

from pyxel_goal_game.camera3d import Camera3D, Vec3
from pyxel_goal_game.screen_profiles import ScreenProfile

JST = timezone(timedelta(hours=9), name="JST")
NEW_YEAR_DURATION = 154
NEW_YEAR_CUE_FRAME = 502

# Original 5x7 glyph shapes, hand-authored for this particle display.
GLYPHS = {
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000",) * 7,
}
GREETING_LINES = ("HAPPY NEW", "YEAR !")


def is_new_year_window(now: datetime | None = None) -> bool:
    instant = datetime.now(UTC) if now is None else now
    if instant.tzinfo is None:
        raise ValueError("Seasonal date must be timezone aware")
    local = instant.astimezone(JST)
    return local.month == 1 and 1 <= local.day <= 10


@lru_cache(maxsize=1)
def glyph_points() -> tuple[tuple[float, float], ...]:
    result = []
    for line_index, line in enumerate(GREETING_LINES):
        width = len(line) * 6 - 1
        for char_index, char in enumerate(line):
            for y, row in enumerate(GLYPHS[char]):
                for x, on in enumerate(row):
                    if on == "1":
                        result.append(
                            (char_index * 6 + x - (width - 1) / 2, 4.5 - line_index * 9 + 3 - y)
                        )
    return tuple(result)


def hash_phase(index: int, seed: int) -> float:
    return (((index + 1) * 2654435761 + (seed * 2246822519)) & 0xFFFF) / 65536


@dataclass(frozen=True)
class GlyphSpark:
    position: Vec3
    previous: Vec3
    color: int
    has_trail: bool
    phase: float


@dataclass(frozen=True)
class NewYearBurst:
    created_frame: int
    seed: int

    @property
    def particle_count(self) -> int:
        return len(glyph_points())

    def age(self, frame: int) -> int:
        return frame - self.created_frame

    def is_active(self, frame: int) -> bool:
        return 0 <= self.age(frame) < NEW_YEAR_DURATION

    def sparks(
        self, profile: ScreenProfile, camera: Camera3D, frame: int
    ) -> tuple[GlyphSpark, ...]:
        age = self.age(frame)
        if not self.is_active(frame):
            return ()
        cy, sy = math.cos(camera.yaw), math.sin(camera.yaw)
        cp, sp = math.cos(camera.pitch), math.sin(camera.pitch)
        spacing = profile.box_width / 62.0
        center_y = profile.box_height * 0.23

        def position(x: float, y: float, phase: float, t: int) -> Vec3:
            part = max(0, min(1, t / 42))
            ease = part * part * (3 - 2 * part)
            arc = math.sin(math.pi * part) * 4.2
            theta = phase * math.tau
            u = (x * ease + math.cos(theta) * arc) * spacing
            v = (y * ease + math.sin(theta) * arc - max(0, t - 106) * 0.055) * spacing
            return Vec3(cy * u - sy * sp * v, center_y + cp * v, -sy * u - cy * sp * v)

        opacity = 1.0 if age < 102 else max(0, 1 - (age - 102) / (NEW_YEAR_DURATION - 102))
        sparks = []
        for n, (x, y) in enumerate(glyph_points()):
            phase = hash_phase(n, self.seed)
            if phase >= opacity:
                continue
            col = 7 if phase < 0.48 else 10 if phase < 0.86 else 9
            if opacity < 0.30:
                col = 4
            elif opacity < 0.60:
                col = 9
            sparks.append(
                GlyphSpark(
                    position(x, y, phase, age),
                    position(x, y, phase, max(0, age - 2)),
                    col,
                    age < 42 and n % 3 == 0,
                    phase,
                )
            )
        return tuple(sparks)
