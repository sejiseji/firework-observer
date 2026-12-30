from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from dataclasses import replace
from random import Random
from typing import Any

from pyxel_goal_game.ambient_box_stars import BoxStarField, build_box_star_field
from pyxel_goal_game.camera3d import Camera3D, Vec3
from pyxel_goal_game.firework_bursts import RingOrientationBank, build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime import show_controller
from pyxel_goal_game.runtime.audio import RuntimeAudio
from pyxel_goal_game.runtime.camera_motion import (
    compute_pitch_sway,
    get_auto_rotate_yaw_delta,
)
from pyxel_goal_game.runtime.effects import (
    FIREWORK_PRESETS_BY_KIND,
    GLITTER_RESIDUE_MAX,
    ActiveParticle,
    ActiveShell,
    DelayedMiniBurst,
    GlitterResidue,
    build_active_particles_for_burst,
    build_delayed_mini_burst_garnish,
    build_delayed_mini_burst_particles,
    build_glitter_residue,
    build_secondary_particles,
    create_active_shell,
)
from pyxel_goal_game.runtime.gala import build_gala_children, expand_gala_particles
from pyxel_goal_game.runtime.mobile_ui import MobilePanelDraft
from pyxel_goal_game.runtime.new_year import NEW_YEAR_CUE_FRAME, NewYearBurst, is_new_year_window
from pyxel_goal_game.runtime.particle_budget import allocate_particle_budgets
from pyxel_goal_game.runtime.show_schedule import (
    INWARD_PAIR_REPEAT_FRAMES,
    PERSISTENT_SALVO_REPEAT_FRAMES,
    RuntimeLaunchSchedule,
    RuntimeLaunchSlot,
    build_fixed_salvo_schedule,
    build_inward_pair_salvo_schedule,
    build_single_launch_schedule,
)
from pyxel_goal_game.runtime.starmine import STARMINE_REPEAT_FRAMES, build_starmine_cues
from pyxel_goal_game.runtime.state import (
    DEFAULT_FIREWORK_KIND,
    MIN_SALVO_COUNT,
    RuntimeShowState,
    SalvoCountMode,
)
from pyxel_goal_game.runtime.ufo import (
    UfoState,
    initial_ufo_state,
    toggle_ufo_enabled,
    update_ufo_state,
)
from pyxel_goal_game.scenery_presets import (
    SCENERY_PRESET_NAMES,
    SceneryPreset,
    get_scenery_preset,
)
from pyxel_goal_game.screen_profiles import get_screen_profile
from pyxel_goal_game.wire_box import WireBox

AUTO_LAUNCH_FRAMES = 180
RING_ORIENTATION_BANK_SEED = 20260623
RUNTIME_RANDOM_SEED = 20260625
DEFAULT_RUNTIME_PROFILE_NAME = "iphone16_balanced"
MOBILE_INWARD_PAIR_CHOICE = 6
MOBILE_SALVO_COUNT_CHOICES = (1, 2, 3, 4, 5, MOBILE_INWARD_PAIR_CHOICE, None)
RANDOM_SALVO_COUNT_CHOICES = (1, 2, 3, 4, 5, MOBILE_INWARD_PAIR_CHOICE)

try:
    import pyxel
except ModuleNotFoundError:
    pyxel: Any = None


def require_pyxel() -> Any:
    if pyxel is None:
        raise RuntimeError(
            "Pyxel is required to launch Firework Observer. "
            "Install project dependencies or use the project virtual environment."
        )
    return pyxel


def choose_random_salvo_count_choice(*, seed: int) -> int:
    if seed < 0:
        msg = "seed must be non-negative"
        raise ValueError(msg)
    return Random(seed).randint(MIN_SALVO_COUNT, MOBILE_INWARD_PAIR_CHOICE)


class RuntimeApp:
    def __init__(self, profile_name: str = DEFAULT_RUNTIME_PROFILE_NAME) -> None:
        require_pyxel()
        from pyxel_goal_game.runtime.input import handle_runtime_input
        from pyxel_goal_game.runtime.render import RuntimeRenderer

        self.profile = get_screen_profile(profile_name)
        self.state = RuntimeShowState(
            profile_name=profile_name,
            selected_firework_kind=DEFAULT_FIREWORK_KIND,
        )
        self.camera = Camera3D.from_profile(self.profile)
        self.box = WireBox.from_profile(self.profile)
        self.ring_orientation_bank: RingOrientationBank = build_ring_orientation_bank(
            seed=RING_ORIENTATION_BANK_SEED,
            count=24,
        )
        self._paused_frame_offset = 0
        self._pause_runtime_frame = 0
        self._pause_simulation_frame = 0
        self.gala_mode = False
        self.starmine_mode = False
        self.next_starmine_frame = 0
        self.newyear_burst: NewYearBurst | None = None
        self.newyear_due_frame: int | None = None
        self.particles: list[ActiveParticle] = []
        self.glitter: list[GlitterResidue] = []
        self.shells: list[ActiveShell] = []
        self.mini_bursts: list[DelayedMiniBurst] = []
        self.preview_rng = Random(RUNTIME_RANDOM_SEED)
        self.last_launched_kind = DEFAULT_FIREWORK_KIND
        self.next_persistent_salvo_frame = 0
        self.mobile_salvo_count_choice: int | None = 1
        self.debug = True
        self.mobile_panel_open = False
        self.mobile_panel_draft = MobilePanelDraft.from_state(self.state)
        self.mobile_pointer_down = False
        self.mobile_dragging = False
        self.mobile_drag_start_x = 0
        self.mobile_drag_start_y = 0
        self.mobile_drag_last_x = 0
        self.mobile_drag_last_y = 0
        self.scenery = self.load_scenery()
        self.star_field: BoxStarField = build_box_star_field(self.profile)
        self.ufo_state: UfoState = initial_ufo_state(
            enabled=self.state.toggles.ufo_enabled,
        )
        self.handle_runtime_input = handle_runtime_input
        self.renderer = RuntimeRenderer(self)
        pyxel.init(
            self.profile.width,
            self.profile.height,
            fps=60,
            title=f"Firework Observer Runtime - {self.profile.name}",
        )
        pyxel.mouse(True)
        self.audio = RuntimeAudio(
            pyxel=pyxel,
            enabled=self.state.toggles.audio_enabled,
            bgm_enabled=self.state.toggles.bgm_enabled,
        )
        self.audio.setup()
        self.audio.start_bgm()

    @property
    def particle_limit(self) -> int:
        base = self.profile.max_particles
        if getattr(self, "gala_mode", False):
            backend_layer = getattr(getattr(self, "renderer", None), "rust_particles", None)
            backend = getattr(backend_layer, "backend", "python")
            if backend in ("native", "wasm"):
                base *= 4
        text = getattr(self, "newyear_burst", None)
        # Letter particles share the same total scene budget.
        return max(1, base - (text.particle_count if text is not None else 0))

    def toggle_gala(self) -> None:
        self.gala_mode = not getattr(self, "gala_mode", False)

    def toggle_starmine(self) -> None:
        self.starmine_mode = not getattr(self, "starmine_mode", False)
        if self.starmine_mode:
            self.next_starmine_frame = self.simulation_frame
        else:
            self.newyear_due_frame = None
            # Let already-airborne shells finish; cancel only future STAR cues.
            frame = self.simulation_frame
            self.shells = [s for s in self.shells
                           if s.show_source != "starmine" or s.has_started(frame)]

    def schedule_starmine_if_needed(self) -> None:
        if self.simulation_frame < self.next_starmine_frame:
            return
        cues = build_starmine_cues(self.profile, self.state.seed_base)
        frame = self.simulation_frame
        for cue in cues:
            shell = create_active_shell(
                launch_frame=frame+cue.launch_offset, firework_kind=cue.kind,
                launch_position=cue.launch_origin, burst_position=cue.burst_origin,
                seed=cue.seed, box_height=self.profile.box_height, rng=Random(cue.seed),
                particle_budget=max(1,self.particle_limit//cue.budget_divisor),
            )
            self.shells.append(replace(shell,flight_frames=cue.flight_frames,
                                       show_source="starmine"))
        self.state = show_controller.advance_seed_base(self.state,len(cues)*3+1)
        self.next_starmine_frame = frame+STARMINE_REPEAT_FRAMES
        self.newyear_due_frame = frame + NEW_YEAR_CUE_FRAME

    def new_year_allowed(self) -> bool:
        clock = getattr(self, "seasonal_clock", None)
        return is_new_year_window(clock() if clock is not None else None)

    def start_new_year(self) -> None:
        if self.state.paused or not self.new_year_allowed():
            return
        self.newyear_burst = NewYearBurst(self.simulation_frame,self.state.seed_base)
        self.state = show_controller.advance_seed_base(self.state,1)

    def update_new_year(self) -> None:
        due = getattr(self,"newyear_due_frame",None)
        if due is not None and self.simulation_frame>=due:
            self.newyear_due_frame=None
            self.start_new_year()
        text = getattr(self,"newyear_burst",None)
        if text is not None and (
            not text.is_active(self.simulation_frame) or not self.new_year_allowed()
        ):
            self.newyear_burst=None

    @property
    def paused(self) -> bool:
        return self.state.paused

    @property
    def simulation_frame(self) -> int:
        if self.state.paused:
            return self._pause_simulation_frame
        return pyxel.frame_count - getattr(self, "_paused_frame_offset", 0)

    def toggle_pause(self) -> None:
        if self.state.paused:
            self._paused_frame_offset = getattr(self, "_paused_frame_offset", 0) + (
                pyxel.frame_count - self._pause_runtime_frame
            )
        else:
            self._pause_simulation_frame = self.simulation_frame
            self._pause_runtime_frame = pyxel.frame_count
        self.state = replace(self.state, paused=not self.paused)

    @property
    def burst_label(self) -> str:
        return FIREWORK_PRESETS_BY_KIND[self.state.selected_firework_kind].label

    @property
    def last_launched_label(self) -> str:
        return FIREWORK_PRESETS_BY_KIND[self.last_launched_kind].label

    @property
    def mode_label(self) -> str:
        return "RANDOM" if self.state.toggles.random_firework_mode else "SEQ"

    def run(self) -> None:
        pyxel.run(self.update, self.draw)

    def update(self) -> None:
        self.handle_runtime_input(self)
        self.state = replace(self.state, frame_count=self.simulation_frame)
        if self.state.toggles.auto_rotate:
            mode = self.state.auto_rotate_speed_mode
            self.camera.target_yaw += get_auto_rotate_yaw_delta(mode)
            self.camera.target_pitch = compute_pitch_sway(
                frame=pyxel.frame_count,
                mode=mode,
            )
        self.camera.step_toward_target()
        self.update_ufo()
        if self.state.paused:
            return
        if getattr(self, "starmine_mode", False):
            self.schedule_starmine_if_needed()
        else:
            if (
                self.state.toggles.auto_launch
                and self.simulation_frame % AUTO_LAUNCH_FRAMES == 0
                and getattr(self, "_last_auto_launch_frame", None) != self.simulation_frame
            ):
                self._last_auto_launch_frame = self.simulation_frame
                self.schedule_mobile_auto_launch()
            self.schedule_persistent_salvo_if_needed()
        self.update_new_year()
        self.update_shells()
        self.launch_due_mini_bursts()
        for particle in self.particles:
            particle.step()
        for glitter in self.glitter:
            glitter.step()
        self.launch_secondary_bursts()
        self.particles = [
            particle for particle in self.particles if particle.is_alive()
        ][-self.particle_limit :]
        self.glitter = [
            glitter for glitter in self.glitter if glitter.is_alive()
        ][-GLITTER_RESIDUE_MAX:]

    def draw(self) -> None:
        self.renderer.draw()

    def handle_space_cycle(self) -> None:
        if self.state.toggles.random_firework_mode:
            self.state = replace(
                self.state,
                selected_firework_kind=self.last_launched_kind,
                toggles=replace(self.state.toggles, random_firework_mode=False),
            )
        else:
            self.state = show_controller.cycle_firework_kind(self.state)

    def handle_mobile_firework_cycle(self) -> None:
        self.state = show_controller.cycle_mobile_firework_kind(self.state)
        if self.state.selected_firework_kind is FireworkKind.GRAND_SPHERE:
            self.mobile_salvo_count_choice = 1
            self.state = replace(
                self.state,
                toggles=replace(self.state.toggles, random_firework_mode=False),
                salvo_count=1,
            )

    def enable_random_mode(self) -> None:
        self.state = replace(
            self.state,
            toggles=replace(self.state.toggles, random_firework_mode=True),
        )

    def cycle_scenery(self) -> None:
        current_index = SCENERY_PRESET_NAMES.index(self.state.selected_scenery_name)
        next_name = SCENERY_PRESET_NAMES[
            (current_index + 1) % len(SCENERY_PRESET_NAMES)
        ]
        self.state = replace(self.state, selected_scenery_name=next_name)
        self.scenery = self.load_scenery()

    def load_scenery(self) -> SceneryPreset:
        return get_scenery_preset(
            self.state.selected_scenery_name,
            profile=self.profile,
        )

    def reset_camera(self) -> None:
        self.camera.yaw = 0.6
        self.camera.pitch = 0.3
        self.camera.zoom = 1.0
        self.camera.target_yaw = 0.6
        self.camera.target_pitch = 0.3
        self.camera.target_zoom = 1.0

    def toggle_audio(self) -> None:
        self.state = show_controller.toggle_audio(self.state)
        self.audio.set_enabled(self.state.toggles.audio_enabled)

    def toggle_bgm(self) -> None:
        self.state = show_controller.toggle_bgm(self.state)
        self.audio.set_bgm_enabled(self.state.toggles.bgm_enabled)

    def toggle_ufo(self) -> None:
        self.state = show_controller.toggle_ufo(self.state)
        self.ufo_state = toggle_ufo_enabled(
            self.ufo_state,
            frame=pyxel.frame_count,
        )

    def refresh_mobile_panel_draft(self) -> None:
        self.mobile_panel_draft = MobilePanelDraft.from_state(self.state)

    def apply_mobile_toggle(self, key: str) -> None:
        if key == "random_firework_mode":
            self.state = show_controller.toggle_random_mode(self.state)
        elif key == "height_variation":
            self.state = show_controller.toggle_height_variation(self.state)
        elif key == "auto_launch":
            self.toggle_mobile_auto_launch()
        elif key == "auto_rotate":
            self.state = show_controller.toggle_auto_rotate(self.state)
        elif key == "interior_stars_visible":
            self.state = show_controller.toggle_stars(self.state)
        elif key == "ufo_enabled":
            self.toggle_ufo()
        elif key == "audio_enabled":
            self.toggle_audio()
        elif key == "bgm_enabled":
            self.toggle_bgm()
        elif key == "scenery_visible":
            self.state = show_controller.toggle_scenery_visible(self.state)
        elif key == "box_nearest_vertical_edge_hidden":
            self.state = show_controller.toggle_box_nearest_vertical_edge_hidden(self.state)
        else:
            msg = f"unknown mobile toggle: {key}"
            raise ValueError(msg)
        self.refresh_mobile_panel_draft()

    def cycle_mobile_auto_rotate_speed(self) -> None:
        self.state = show_controller.cycle_auto_rotate_speed(self.state)
        self.refresh_mobile_panel_draft()

    def update_ufo(self) -> None:
        self.ufo_state = update_ufo_state(
            self.ufo_state,
            frame=pyxel.frame_count,
            profile=self.profile,
            seed=RUNTIME_RANDOM_SEED,
        )

    def launch(self) -> None:
        if self.state.paused:
            return
        schedule = build_single_launch_schedule(
            profile=self.profile,
            start_frame=self.simulation_frame,
            seed=self.state.seed_base,
            selected_firework_kind=self.state.selected_firework_kind,
            random_firework_mode=self.state.toggles.random_firework_mode,
            random_seed=self.state.seed_base,
            previous_firework_kind=self.last_launched_kind,
            height_variation=self.state.toggles.height_variation,
            height_seed=self.state.seed_base,
        )
        self.schedule_runtime_launches(schedule)
        self.state = show_controller.advance_seed_base(self.state, len(schedule.slots))

    def start_fixed_salvo_loop(self, count: int) -> None:
        if self.state.paused:
            return
        self.state = show_controller.set_fixed_salvo_mode(self.state, count)
        self.schedule_salvo(count)
        self.next_persistent_salvo_frame = self.simulation_frame + PERSISTENT_SALVO_REPEAT_FRAMES

    def start_random_salvo_loop(self) -> None:
        if self.state.paused:
            return
        self.state = show_controller.set_random_salvo_mode(self.state)
        repeat_frames = self.schedule_random_count_salvo()
        self.next_persistent_salvo_frame = self.simulation_frame + repeat_frames

    def start_inward_pair_salvo_loop(self) -> None:
        if self.state.paused:
            return
        self.state = show_controller.set_inward_pair_salvo_mode(self.state)
        self.schedule_inward_pair_salvo()
        self.next_persistent_salvo_frame = self.simulation_frame + INWARD_PAIR_REPEAT_FRAMES

    def cycle_mobile_salvo_count_choice(self) -> None:
        index = MOBILE_SALVO_COUNT_CHOICES.index(self.mobile_salvo_count_choice)
        self.mobile_salvo_count_choice = MOBILE_SALVO_COUNT_CHOICES[
            (index + 1) % len(MOBILE_SALVO_COUNT_CHOICES)
        ]
        if self.mobile_salvo_count_choice != 1:
            RuntimeApp.replace_grand_sphere_for_salvo(self)
        if self.mobile_salvo_count_choice is None:
            if self.state.salvo_count_mode is not SalvoCountMode.OFF:
                self.state = show_controller.set_random_salvo_mode(self.state)
            return
        if self.mobile_salvo_count_choice == MOBILE_INWARD_PAIR_CHOICE:
            if self.state.salvo_count_mode is not SalvoCountMode.OFF:
                self.state = show_controller.set_inward_pair_salvo_mode(self.state)
            return
        if self.state.salvo_count_mode is SalvoCountMode.OFF:
            self.state = replace(self.state, salvo_count=self.mobile_salvo_count_choice)
            return
        self.state = show_controller.set_fixed_salvo_mode(
            self.state,
            self.mobile_salvo_count_choice,
        )

    def start_mobile_salvo_loop(self) -> None:
        if self.mobile_salvo_count_choice is None:
            self.start_random_salvo_loop()
        elif self.mobile_salvo_count_choice == MOBILE_INWARD_PAIR_CHOICE:
            self.start_inward_pair_salvo_loop()
        else:
            self.start_fixed_salvo_loop(self.mobile_salvo_count_choice)

    def toggle_mobile_auto_launch(self) -> None:
        enabling = not self.state.toggles.auto_launch
        self.state = show_controller.toggle_auto_launch(self.state)
        if (
            enabling
            and self.mobile_salvo_count_choice is not None
            and self.mobile_salvo_count_choice != MOBILE_INWARD_PAIR_CHOICE
        ):
            self.state = replace(self.state, salvo_count=self.mobile_salvo_count_choice)

    def schedule_mobile_auto_launch(self) -> None:
        if self.mobile_salvo_count_choice is None:
            self.schedule_random_count_salvo()
        elif self.mobile_salvo_count_choice == MOBILE_INWARD_PAIR_CHOICE:
            self.schedule_inward_pair_salvo()
        elif self.mobile_salvo_count_choice == 1:
            self.launch()
        else:
            self.schedule_salvo(self.mobile_salvo_count_choice)

    def mobile_salvo_count_label(self) -> str:
        if self.mobile_salvo_count_choice is None:
            return "RND"
        return str(self.mobile_salvo_count_choice)

    def replace_grand_sphere_for_salvo(self) -> None:
        if self.state.selected_firework_kind is FireworkKind.GRAND_SPHERE:
            self.state = replace(self.state, selected_firework_kind=DEFAULT_FIREWORK_KIND)

    def schedule_salvo(self, count: int) -> None:
        if self.state.paused:
            return
        if count == 1 and self.state.selected_firework_kind is FireworkKind.GRAND_SPHERE:
            self.launch()
            return
        RuntimeApp.replace_grand_sphere_for_salvo(self)
        schedule = build_fixed_salvo_schedule(
            count=count,
            profile=self.profile,
            start_frame=self.simulation_frame,
            base_seed=self.state.seed_base,
            selected_firework_kind=self.state.selected_firework_kind,
            random_firework_mode=self.state.toggles.random_firework_mode,
            random_seed=self.state.seed_base,
            previous_firework_kind=self.last_launched_kind,
            height_variation=self.state.toggles.height_variation,
            height_seed=self.state.seed_base,
        )
        self.schedule_runtime_launches(schedule)
        self.state = show_controller.advance_seed_base(self.state, len(schedule.slots))

    def schedule_random_count_salvo(self) -> int:
        if self.state.paused:
            return PERSISTENT_SALVO_REPEAT_FRAMES
        choice = choose_random_salvo_count_choice(seed=self.state.seed_base)
        if choice == MOBILE_INWARD_PAIR_CHOICE:
            RuntimeApp.replace_grand_sphere_for_salvo(self)
            self.schedule_inward_pair_salvo()
            return INWARD_PAIR_REPEAT_FRAMES
        if choice != 1:
            RuntimeApp.replace_grand_sphere_for_salvo(self)
        schedule = build_fixed_salvo_schedule(
            count=choice,
            profile=self.profile,
            start_frame=self.simulation_frame,
            base_seed=self.state.seed_base,
            selected_firework_kind=self.state.selected_firework_kind,
            random_firework_mode=self.state.toggles.random_firework_mode,
            random_seed=self.state.seed_base,
            previous_firework_kind=self.last_launched_kind,
            height_variation=self.state.toggles.height_variation,
            height_seed=self.state.seed_base,
        )
        self.schedule_runtime_launches(schedule)
        self.state = show_controller.advance_seed_base(self.state, len(schedule.slots))
        return PERSISTENT_SALVO_REPEAT_FRAMES

    def schedule_inward_pair_salvo(self) -> None:
        if self.state.paused:
            return
        RuntimeApp.replace_grand_sphere_for_salvo(self)
        schedule = build_inward_pair_salvo_schedule(
            profile=self.profile,
            start_frame=self.simulation_frame,
            base_seed=self.state.seed_base,
            selected_firework_kind=self.state.selected_firework_kind,
            random_firework_mode=self.state.toggles.random_firework_mode,
            random_seed=self.state.seed_base,
            previous_firework_kind=self.last_launched_kind,
            height_variation=self.state.toggles.height_variation,
            height_seed=self.state.seed_base,
        )
        self.schedule_runtime_launches(schedule)
        self.state = show_controller.advance_seed_base(self.state, len(schedule.slots))

    def schedule_persistent_salvo_if_needed(self) -> None:
        if (
            self.state.salvo_count_mode is not SalvoCountMode.OFF
            and self.simulation_frame >= self.next_persistent_salvo_frame
        ):
            if self.state.salvo_count_mode is SalvoCountMode.RANDOM:
                repeat_frames = self.schedule_random_count_salvo()
            elif self.state.salvo_count_mode is SalvoCountMode.INWARD_PAIR:
                self.schedule_inward_pair_salvo()
                repeat_frames = INWARD_PAIR_REPEAT_FRAMES
            else:
                self.schedule_salvo(self.state.salvo_count)
                repeat_frames = PERSISTENT_SALVO_REPEAT_FRAMES
            self.next_persistent_salvo_frame = self.simulation_frame + repeat_frames

    def schedule_runtime_launches(self, schedule: RuntimeLaunchSchedule) -> None:
        for slot in schedule.slots:
            self.schedule_runtime_slot(schedule=schedule, slot=slot)

    def schedule_runtime_slot(
        self,
        *,
        schedule: RuntimeLaunchSchedule,
        slot: RuntimeLaunchSlot,
    ) -> None:
        self.shells.append(
            create_active_shell(
                launch_frame=schedule.start_frame + slot.frame_offset,
                firework_kind=slot.firework_kind,
                launch_position=slot.launch_origin,
                burst_position=slot.burst_origin,
                seed=slot.seed,
                box_height=self.profile.box_height,
                rng=self.preview_rng,
                particle_budget=self.particle_limit // len(schedule.slots),
            )
        )

    def update_shells(self) -> None:
        if not self.shells:
            return
        active: list[ActiveShell] = []
        for shell in self.shells:
            if not shell.has_started(self.simulation_frame):
                active.append(shell)
                continue
            if shell.is_complete(self.simulation_frame):
                self.launch_burst(
                    firework_kind=shell.firework_kind,
                    origin=shell.burst_position,
                    seed=shell.seed,
                    particle_budget=shell.particle_budget,
                )
                continue
            shell.history.append(shell.current_position(self.simulation_frame))
            active.append(shell)
        self.shells = active

    def launch_burst(
        self,
        *,
        firework_kind: FireworkKind,
        origin: Vec3,
        seed: int,
        particle_budget: int | None = None,
    ) -> None:
        self.last_launched_kind = firework_kind
        self.audio.play_explosion(pyxel.frame_count)
        main_particles = build_active_particles_for_burst(
            firework_kind=firework_kind,
            origin=origin,
            seed=seed,
            orientation_bank=self.ring_orientation_bank,
            particle_budget=particle_budget,
        )
        if getattr(self, "gala_mode", False):
            total = min(
                self.particle_limit,
                particle_budget if particle_budget is not None else self.particle_limit,
            )
            # Reserve the last fifth for delayed secondary bursts and overlapping shells.
            extra_budget = max(len(main_particles), total*4//5)
            main_particles = expand_gala_particles(
                main_particles, kind=firework_kind, seed=seed, budget=extra_budget,
            )
            self.mini_bursts.extend(build_gala_children(
                kind=firework_kind, origin=origin, frame=self.simulation_frame,
                seed=seed, half_width=self.profile.box_width/2,
                half_height=self.profile.box_height/2, half_depth=self.profile.box_depth/2,
                budget=total-len(main_particles),
            ))
        self.particles.extend(main_particles)
        self.glitter.extend(
            build_glitter_residue(
                firework_kind=firework_kind,
                origin=origin,
                seed=seed,
            )
        )
        self.mini_bursts.extend(
            build_delayed_mini_burst_garnish(
                firework_kind=firework_kind,
                origin=origin,
                burst_frame=self.simulation_frame,
                seed=seed,
            )
        )
        if len(self.particles) > self.particle_limit:
            self.particles = self.particles[-self.particle_limit :]

    def launch_due_mini_bursts(self) -> None:
        due = [burst for burst in self.mini_bursts if self.simulation_frame >= burst.trigger_frame]
        self.mini_bursts = [
            burst for burst in self.mini_bursts if self.simulation_frame < burst.trigger_frame
        ]
        budgets = allocate_particle_budgets(
            tuple(burst.spec.particle_count for burst in due),
            max(0, self.particle_limit - len(self.particles)),
        )
        for burst, budget in zip(due, budgets, strict=True):
            self.particles.extend(
                build_delayed_mini_burst_particles(burst, particle_budget=budget)
            )

    def launch_secondary_bursts(self) -> None:
        due = [
            particle for particle in self.particles
            if particle.secondary_burst is not None
            and not particle.secondary_triggered
            and particle.age >= particle.secondary_burst.delay_frames
        ]
        budgets = allocate_particle_budgets(
            tuple(particle.secondary_burst.particle_count for particle in due),
            max(0, self.particle_limit - sum(p.is_alive() for p in self.particles)),
        )
        for particle, budget in zip(due, budgets, strict=True):
            particle.secondary_triggered = True
            self.particles.extend(build_secondary_particles(particle, particle_budget=budget))

    def salvo_label(self) -> str:
        if self.state.salvo_count_mode is SalvoCountMode.OFF:
            return "off"
        if self.state.salvo_count_mode is SalvoCountMode.RANDOM:
            return "random"
        if self.state.salvo_count_mode is SalvoCountMode.INWARD_PAIR:
            return "inward"
        return str(self.state.salvo_count)


def normalize_runtime_argv(argv: Sequence[str]) -> list[str]:
    normalized = list(argv)
    if (
        len(normalized) >= 2
        and normalized[0] == "run"
        and normalized[1].endswith(".py")
    ):
        return normalized[2:]
    return normalized


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the official Firework Observer runtime.")
    parser.add_argument(
        "--profile",
        default=DEFAULT_RUNTIME_PROFILE_NAME,
        choices=("classic", "iphone16_balanced", "iphone16_large"),
        help="Screen profile to run.",
    )
    return parser.parse_args(normalize_runtime_argv(sys.argv[1:] if argv is None else argv))


def main() -> None:
    args = parse_args()
    RuntimeApp(profile_name=args.profile).run()


if __name__ == "__main__":
    main()
