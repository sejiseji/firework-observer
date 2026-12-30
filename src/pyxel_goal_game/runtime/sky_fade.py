"""World-space clearance and stable fade above ordinary roofs (landmarks ignored)."""

from __future__ import annotations

from dataclasses import dataclass

from pyxel_goal_game.camera3d import Vec3


@dataclass(frozen=True)
class SkyFadeBand:
    cut: float
    start: float

    @classmethod
    def above_roof(cls, roof: float, box_height: float) -> SkyFadeBand:
        # Conservatively above ordinary building roofs; landmarks are ignored.
        cut = roof + max(2.0, 0.03 * box_height)
        return cls(cut, cut + max(6.0, 0.12 * box_height))

    def floor(self, phase: float) -> float:
        return self.cut + min(1.0, max(0.0, phase)) * (self.start - self.cut)

    def shade(self, color: int, y: float, middle: int, dark: int) -> int:
        amount = (y - self.cut) / (self.start - self.cut)
        if amount < 0.28:
            return dark
        if amount < 0.62 and color != dark:
            return middle
        return color


def clip_above(a: Vec3, b: Vec3, floor: float) -> tuple[Vec3, Vec3] | None:
    """No rendered endpoint below the plane, even across a high-speed step."""
    if a.y <= floor and b.y <= floor:
        return None
    if a.y < floor:
        t = (floor - a.y) / (b.y - a.y)
        a = Vec3(a.x + (b.x - a.x) * t, floor, a.z + (b.z - a.z) * t)
    elif b.y < floor:
        t = (floor - b.y) / (a.y - b.y)
        b = Vec3(b.x + (a.x - b.x) * t, floor, b.z + (a.z - b.z) * t)
    return a, b


def spawn_fade_phase(velocity: Vec3, life: int, color: int) -> float:
    """Spawn-local deterministic threshold, never depends on camera/frame."""
    x = int(abs(velocity.x) * 1000003)
    y = int(abs(velocity.y) * 1000033)
    z = int(abs(velocity.z) * 1000037)
    return ((x ^ (y * 17) ^ (z * 257) ^ (life * 997) ^ (color * 1093)) & 0xFFFF) / 65536
