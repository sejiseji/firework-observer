from __future__ import annotations

from dataclasses import dataclass, replace

from pyxel_goal_game.runtime.state import AutoRotateSpeedMode, RuntimeShowState

MENU_BUTTON_WIDTH = 44
MENU_BUTTON_HEIGHT = 20
MENU_BUTTON_MARGIN = 4
PANEL_WIDTH = 228
PANEL_HEIGHT = 420
PANEL_MARGIN = 4
CHECKBOX_SIZE = 12
CHECKBOX_ROW_HEIGHT = 24
SALVO_COUNT_BUTTON_Y = 42
CHECKBOX_START_Y = 66
BOTTOM_BUTTON_Y = 368
BOTTOM_BUTTON_WIDTH = 64
BOTTOM_BUTTON_GAP = 8
ACTION_BUTTON_HEIGHT = 26
AUDIO_BGM_ROW_INDEX = 6
CITY_ROW_INDEX = 7


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    width: int
    height: int

    def contains(self, x: int, y: int) -> bool:
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height


@dataclass(frozen=True)
class MobileToggleSpec:
    key: str
    label: str


MOBILE_TOGGLE_SPECS = (
    MobileToggleSpec("random_firework_mode", "random"),
    MobileToggleSpec("height_variation", "height"),
    MobileToggleSpec("auto_launch", "auto"),
    MobileToggleSpec("auto_rotate", "rotate"),
    MobileToggleSpec("interior_stars_visible", "stars"),
    MobileToggleSpec("ufo_enabled", "ufo"),
    MobileToggleSpec("audio_enabled", "audio"),
    MobileToggleSpec("scenery_visible", "city"),
)


@dataclass(frozen=True)
class MobilePanelDraft:
    random_firework_mode: bool
    height_variation: bool
    auto_launch: bool
    auto_rotate: bool
    interior_stars_visible: bool
    ufo_enabled: bool
    audio_enabled: bool
    bgm_enabled: bool
    scenery_visible: bool
    box_nearest_vertical_edge_hidden: bool
    auto_rotate_speed_mode: AutoRotateSpeedMode

    @classmethod
    def from_state(cls, state: RuntimeShowState) -> MobilePanelDraft:
        return cls(
            random_firework_mode=state.toggles.random_firework_mode,
            height_variation=state.toggles.height_variation,
            auto_launch=state.toggles.auto_launch,
            auto_rotate=state.toggles.auto_rotate,
            interior_stars_visible=state.toggles.interior_stars_visible,
            ufo_enabled=state.toggles.ufo_enabled,
            audio_enabled=state.toggles.audio_enabled,
            bgm_enabled=state.toggles.bgm_enabled,
            scenery_visible=state.toggles.scenery_visible,
            box_nearest_vertical_edge_hidden=(
                state.toggles.box_nearest_vertical_edge_hidden
            ),
            auto_rotate_speed_mode=state.auto_rotate_speed_mode,
        )

    def toggle(self, key: str) -> MobilePanelDraft:
        if key not in {spec.key for spec in MOBILE_TOGGLE_SPECS}:
            msg = f"unknown mobile toggle: {key}"
            raise ValueError(msg)
        return replace(self, **{key: not getattr(self, key)})

    def cycle_auto_rotate_speed(self) -> MobilePanelDraft:
        order = (
            AutoRotateSpeedMode.SLOW,
            AutoRotateSpeedMode.NORMAL,
            AutoRotateSpeedMode.FAST,
        )
        index = order.index(self.auto_rotate_speed_mode)
        return replace(self, auto_rotate_speed_mode=order[(index + 1) % len(order)])


def menu_button_rect(screen_width: int) -> Rect:
    return Rect(
        x=screen_width - MENU_BUTTON_WIDTH - MENU_BUTTON_MARGIN,
        y=MENU_BUTTON_MARGIN,
        width=MENU_BUTTON_WIDTH,
        height=MENU_BUTTON_HEIGHT,
    )


def panel_rect(screen_width: int, screen_height: int) -> Rect:
    width = min(PANEL_WIDTH, max(96, screen_width - PANEL_MARGIN * 2))
    height = min(PANEL_HEIGHT, max(96, screen_height - MENU_BUTTON_HEIGHT - PANEL_MARGIN * 3))
    return Rect(
        x=max(PANEL_MARGIN, screen_width - width - PANEL_MARGIN),
        y=MENU_BUTTON_HEIGHT + PANEL_MARGIN,
        width=width,
        height=height,
    )


def checkbox_rect(panel: Rect, index: int) -> Rect:
    return Rect(
        x=panel.x + 10,
        y=panel.y + CHECKBOX_START_Y + 6 + index * CHECKBOX_ROW_HEIGHT,
        width=CHECKBOX_SIZE,
        height=CHECKBOX_SIZE,
    )


def checkbox_row_rect(panel: Rect, index: int) -> Rect:
    return Rect(
        x=panel.x + 6,
        y=panel.y + CHECKBOX_START_Y + index * CHECKBOX_ROW_HEIGHT,
        width=panel.width - 8,
        height=CHECKBOX_ROW_HEIGHT,
    )


def audio_toggle_rect(panel: Rect) -> Rect:
    row = checkbox_row_rect(panel, AUDIO_BGM_ROW_INDEX)
    return Rect(row.x, row.y, row.width // 2, row.height)


def bgm_toggle_rect(panel: Rect) -> Rect:
    row = checkbox_row_rect(panel, AUDIO_BGM_ROW_INDEX)
    return Rect(row.x + row.width // 2, row.y, row.width - row.width // 2, row.height)


def bgm_checkbox_rect(panel: Rect) -> Rect:
    row = checkbox_row_rect(panel, AUDIO_BGM_ROW_INDEX)
    return Rect(
        x=row.x + row.width // 2 + 6,
        y=row.y + 6,
        width=CHECKBOX_SIZE,
        height=CHECKBOX_SIZE,
    )


def city_toggle_rect(panel: Rect) -> Rect:
    row = checkbox_row_rect(panel, CITY_ROW_INDEX)
    return Rect(row.x, row.y, row.width // 2, row.height)


def box_edge_hide_toggle_rect(panel: Rect) -> Rect:
    row = checkbox_row_rect(panel, CITY_ROW_INDEX)
    return Rect(row.x + row.width // 2, row.y, row.width - row.width // 2, row.height)


def box_edge_hide_checkbox_rect(panel: Rect) -> Rect:
    row = checkbox_row_rect(panel, CITY_ROW_INDEX)
    return Rect(
        x=row.x + row.width // 2 + 6,
        y=row.y + 6,
        width=CHECKBOX_SIZE,
        height=CHECKBOX_SIZE,
    )


def salvo_count_button_rect(panel: Rect) -> Rect:
    return Rect(panel.x + 10, panel.y + SALVO_COUNT_BUTTON_Y, panel.width - 20, 20)


def speed_button_rect(panel: Rect) -> Rect:
    return Rect(panel.x + 10, panel.y + 266, panel.width - 20, 24)


def launch_button_rect(panel: Rect) -> Rect:
    return Rect(panel.x + 10, panel.y + 300, 70, ACTION_BUTTON_HEIGHT)


def next_button_rect(panel: Rect) -> Rect:
    return Rect(panel.x + 88, panel.y + 300, panel.width - 98, ACTION_BUTTON_HEIGHT)


def random_salvo_button_rect(panel: Rect) -> Rect:
    return Rect(panel.x + 10, panel.y + 334, panel.width - 20, ACTION_BUTTON_HEIGHT)


def zoom_in_button_rect(panel: Rect) -> Rect:
    return Rect(
        panel.x + 10,
        panel.y + BOTTOM_BUTTON_Y,
        BOTTOM_BUTTON_WIDTH,
        ACTION_BUTTON_HEIGHT,
    )


def zoom_out_button_rect(panel: Rect) -> Rect:
    return Rect(
        panel.x + 10 + BOTTOM_BUTTON_WIDTH + BOTTOM_BUTTON_GAP,
        panel.y + BOTTOM_BUTTON_Y,
        BOTTOM_BUTTON_WIDTH,
        ACTION_BUTTON_HEIGHT,
    )


def close_button_rect(panel: Rect) -> Rect:
    return Rect(
        panel.x + 10 + (BOTTOM_BUTTON_WIDTH + BOTTOM_BUTTON_GAP) * 2,
        panel.y + BOTTOM_BUTTON_Y,
        BOTTOM_BUTTON_WIDTH,
        ACTION_BUTTON_HEIGHT,
    )


def pause_button_rect(screen_width: int) -> Rect:
    """Always available beside MENU, outside its panel and the left HUD."""
    menu = menu_button_rect(screen_width)
    return Rect(menu.x - 64 - MENU_BUTTON_MARGIN, menu.y, 64, MENU_BUTTON_HEIGHT)


def gala_button_rect(screen_width: int) -> Rect:
    """New independent toggle; always outside HUD and PAUSE/MENU."""
    return Rect(4,4,48,MENU_BUTTON_HEIGHT)


def starmine_button_rect(screen_width: int) -> Rect:
    """Adjacent to GALA, clear of PAUSE for all portrait profiles."""
    return Rect(56,4,60,MENU_BUTTON_HEIGHT)
