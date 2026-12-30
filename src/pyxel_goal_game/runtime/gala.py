"""Opt-in festival density: keep main shape and derive coherent secondary layers."""

from __future__ import annotations

import math
from dataclasses import replace
from random import Random

from pyxel_goal_game.camera3d import Vec3
from pyxel_goal_game.firework_bursts import SecondaryBurstSpec
from pyxel_goal_game.firework_presets import FireworkKind, TrailPreset, select_firework_palette
from pyxel_goal_game.runtime.effects import ActiveParticle, DelayedMiniBurst

WILLOWS = (FireworkKind.WILLOW, FireworkKind.LONG_WILLOW)
SPHERES = (
    FireworkKind.KIKU,
    FireworkKind.SPHERE_BLOOM,
    FireworkKind.GRAND_SPHERE,
    FireworkKind.PEONY,
    FireworkKind.MULTI_RING,
    FireworkKind.SENRIN,
)


def expand_gala_particles(
    primary: tuple[ActiveParticle, ...],
    *,
    kind: FireworkKind,
    seed: int,
    budget: int,
) -> tuple[ActiveParticle, ...]:
    """Exact primary, then concentric layers with distinct color, fade, trail.
    Stable seed and even sampling ensure the profile's cap never truncates a sector.
    """
    if not primary or kind is FireworkKind.SMILE or len(primary) >= budget:
        return primary
    rng = Random(seed ^ 0x73A19A59)
    palette = select_firework_palette(kind, seed).colors
    result = list(primary)
    extra_count = min(4 * len(primary), budget - len(primary))
    for i in range(extra_count):
        layer = i % 3
        index = ((i // 3) * len(primary) // max(1, (extra_count + 2) // 3) + layer * 7) % len(
            primary
        )
        base = primary[index]
        velocity = base.velocity
        # Outer shell, inner jewel layer, and lingering gold strands.
        factor = (1.04, 0.62, 0.86)[layer] * rng.uniform(0.965, 1.035)
        theta = rng.uniform(-0.10, 0.10)
        if kind in WILLOWS:
            theta += (layer - 1) * 0.075
        v = Vec3(
            (velocity.x * math.cos(theta) - velocity.z * math.sin(theta)) * factor,
            velocity.y * factor,
            (velocity.x * math.sin(theta) + velocity.z * math.cos(theta)) * factor,
        )
        tail = kind in WILLOWS or rng.random() < (0.55 if layer == 2 else 0.31)
        life = max(12, int(base.max_life * (1.10 if layer == 2 else 0.88)))
        color = palette[(index + layer) % len(palette)] if layer != 2 else (10, 9, 7)[index % 3]
        result.append(
            replace(
                base,
                velocity=v,
                life=life,
                max_life=life,
                color=color,
                fade_mid=(9 if layer == 2 else base.fade_mid),
                fade_dark=(4 if layer == 2 else base.fade_dark),
                tip_color=7,
                has_trail=tail,
                trail_until_age=int(life * 0.78),
                trail_strength=1 if layer == 1 else 2,
                trail_draw_every=1 if tail else 2,
                trail_history_frames=(26 if kind in WILLOWS else 13) if tail else 0,
                trail_sparse_step=3,
                trail_sparse_phase=i % 3,
                trail_history=[],
                secondary_burst=None,
                secondary_triggered=False,
                accent_origin=None,
                accent_until_age=0,
                accent_color=0,
                sky_fade_phase=((seed + i * 2654435761) & 0xffff) / 65536,
            )
        )
    return tuple(result)


def build_gala_children(
    *,
    kind: FireworkKind,
    origin: Vec3,
    frame: int,
    seed: int,
    half_width: float,
    half_height: float,
    half_depth: float,
    budget: int,
) -> tuple[DelayedMiniBurst, ...]:
    """A staged bouquet of secondary blossoms, not a screen-space effect."""
    if kind not in SPHERES or budget < 28:
        return ()
    rng = Random(seed ^ 0x681B9E31)
    palette = select_firework_palette(kind, seed).colors
    count = min(9, budget // 28)
    angle = rng.uniform(0, math.tau)
    children = []
    for i in range(count):
        a = angle + i * math.tau / count
        radius = (15.0 + 6.0 * (i % 3)) * min(1.0, half_width / 60.0)

        def clamp(v: float, lim: float) -> float:
            return max(-lim * 0.78, min(lim * 0.78, v))

        at = Vec3(
            clamp(origin.x + radius * math.cos(a), half_width),
            clamp(origin.y + (-8 + 8 * (i % 3)), half_height),
            clamp(origin.z + radius * math.sin(a), half_depth),
        )
        children.append(
            DelayedMiniBurst(
                trigger_frame=frame + 26 + i * 6,
                origin=at,
                spec=SecondaryBurstSpec(
                    delay_frames=0,
                    particle_count=min(44, max(28, budget // count)),
                    seed=rng.randrange(1_000_000_000),
                    speed_range=(0.30, 0.64),
                    life_range=(37, 60),
                    palette=palette,
                    fade_mid=9,
                    fade_dark=5,
                    tip_color=7,
                    drag=0.976,
                    gravity=-0.013,
                    trail=TrailPreset(
                        rate=0.48,
                        speed_threshold=0.26,
                        early_ratio=0.58,
                        strong_speed=0.39,
                        draw_every=1,
                    ),
                ),
            )
        )
    return tuple(children)
