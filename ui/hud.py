"""HUD: 크로스헤어, 플레이어 HP 바, 대시 쿨다운 인디케이터."""

from ursina import Entity, Text, camera, color

import config


class HUD(Entity):
    def __init__(self, player, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)
        self.player = player

        self.crosshair = Entity(
            parent=self,
            model='circle',
            color=color.white,
            scale=config.CROSSHAIR_SIZE,
            z=-1,
        )

        # HP 바 (좌하단)
        bar_x, bar_y = -0.85, -0.42
        self.hp_label = Text(
            parent=self, text='HP', position=(bar_x, bar_y + 0.035), scale=0.7,
        )
        self.hp_bg = Entity(
            parent=self,
            model='quad',
            color=color.rgba(0, 0, 0, 0.6),
            origin=(-0.5, 0),
            position=(bar_x, bar_y),
            scale=(config.HUD_HP_BAR_WIDTH, config.HUD_BAR_HEIGHT),
        )
        self.hp_fill = Entity(
            parent=self,
            model='quad',
            color=color.lime,
            origin=(-0.5, 0),
            position=(bar_x, bar_y, -0.1),
            scale=(config.HUD_HP_BAR_WIDTH, config.HUD_BAR_HEIGHT),
        )

        # 대시 쿨다운 (HP 바 아래)
        dash_y = bar_y - 0.04
        self.dash_bg = Entity(
            parent=self,
            model='quad',
            color=color.rgba(0, 0, 0, 0.6),
            origin=(-0.5, 0),
            position=(bar_x, dash_y),
            scale=(config.HUD_DASH_BAR_WIDTH, config.HUD_DASH_BAR_HEIGHT),
        )
        self.dash_fill = Entity(
            parent=self,
            model='quad',
            color=color.orange,
            origin=(-0.5, 0),
            position=(bar_x, dash_y, -0.1),
            scale=(config.HUD_DASH_BAR_WIDTH, config.HUD_DASH_BAR_HEIGHT),
        )

    def update(self):
        hp_ratio = self.player.hp / self.player.max_hp
        self.hp_fill.scale_x = config.HUD_HP_BAR_WIDTH * hp_ratio

        dash_ratio = self.player.dash_cooldown_ratio
        self.dash_fill.scale_x = config.HUD_DASH_BAR_WIDTH * dash_ratio
        self.dash_fill.color = color.cyan if dash_ratio >= 1 else color.orange
