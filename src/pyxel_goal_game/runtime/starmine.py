"""Virtual, deterministic starmine observation score (no physical pyrotechnics)."""

from __future__ import annotations

from dataclasses import dataclass

from pyxel_goal_game.camera3d import Vec3
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.screen_profiles import ScreenProfile

STARMINE_REPEAT_FRAMES = 660


@dataclass(frozen=True)
class StarmineCue:
    launch_offset: int
    flight_frames: int
    launch_origin: Vec3
    burst_origin: Vec3
    kind: FireworkKind
    seed: int
    budget_divisor: int


def build_starmine_cues(profile: ScreenProfile, seed: int) -> tuple[StarmineCue, ...]:
    """Choreographed low→middle→canopy. Times are virtual simulation frames."""
    hw, hh, hd = profile.box_width / 2, profile.box_height / 2, profile.box_depth / 2
    cues = []

    def add(
        burst_frame: int,
        x: float,
        y: float,
        z: float,
        kind: FireworkKind,
        divisor: int,
        flight: int,
    ):
        cues.append(
            StarmineCue(
                launch_offset=burst_frame - flight,
                flight_frames=flight,
                launch_origin=Vec3(x * hw, -0.91 * hh, z * hd),
                burst_origin=Vec3(x * hw, y * hh, z * hd),
                kind=kind,
                seed=seed + len(cues) * 3 + (burst_frame // 13) % 3,
                budget_divisor=divisor,
            )
        )

    # First wave: jewel-like low flowers sweep across the garden.
    for i, x in enumerate((-0.64, -0.32, 0, 0.32, 0.64)):
        add(
            108 + i * 13,
            x,
            0.18,
            0.08 * (-1) ** i,
            FireworkKind.RING if i % 2 == 0 else FireworkKind.PEONY,
            10,
            96,
        )
    # Mirrored pairs converge and climb, using coherent same-variant seeds.
    for wave, (height, spacing, kind) in enumerate(
        (
            (0.29, 0.64, FireworkKind.KIKU),
            (0.37, 0.48, FireworkKind.SPIRAL),
            (0.45, 0.30, FireworkKind.MULTI_RING),
            (0.48, 0.17, FireworkKind.PEONY),
        )
    ):
        for side in (-1, 1):
            add(207 + wave * 21, spacing * side, height, 0.08 * side, kind, 8, 112)
    # Broad canopy and central bloom, then two golden falling tails.
    for side in (-1, 1):
        add(320, 0.58 * side, 0.31, 0.09 * side, FireworkKind.PEONY, 8, 110)
        add(342, 0.35 * side, 0.47, -0.09 * side, FireworkKind.MULTI_RING, 7, 120)
    add(366, 0, 0.54, 0, FireworkKind.GRAND_SPHERE, 3, 137)
    for side in (-1, 1):
        add(397, 0.44 * side, 0.36, 0.12 * side, FireworkKind.LONG_WILLOW, 5, 115)
    # A final closing pair appears slightly above the low skyline.
    for side in (-1, 1):
        add(446, 0.18 * side, 0.20, -0.12 * side, FireworkKind.KIKU, 8, 100)
    return tuple(sorted(cues, key=lambda cue: cue.launch_offset))
