"""HUD: 크로스헤어, 플레이어 HP 바, 대시 쿨다운,
보스 HP 바(상단, 보스 이름), 목숨 아이콘, 스테이지 번호."""

from ursina import Entity, Text, camera, color

import config


class HUD(Entity):
    def __init__(self, player, stage_manager, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)
        self.player = player
        self.stage_manager = stage_manager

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

        # 보스 HP 바 (화면 상단, 보스 이름 표시)
        boss_bar_y = 0.43
        self.boss_name_label = Text(
            parent=self, text='', origin=(0, 0), position=(0, boss_bar_y + 0.035),
            scale=0.9,
        )
        self.boss_bg = Entity(
            parent=self,
            model='quad',
            color=color.rgba(0, 0, 0, 0.6),
            origin=(-0.5, 0),
            position=(-config.HUD_BOSS_BAR_WIDTH / 2, boss_bar_y),
            scale=(config.HUD_BOSS_BAR_WIDTH, config.HUD_BOSS_BAR_HEIGHT),
        )
        self.boss_fill = Entity(
            parent=self,
            model='quad',
            color=color.red,
            origin=(-0.5, 0),
            position=(-config.HUD_BOSS_BAR_WIDTH / 2, boss_bar_y, -0.1),
            scale=(config.HUD_BOSS_BAR_WIDTH, config.HUD_BOSS_BAR_HEIGHT),
        )

        # 스테이지 번호 + 목숨 아이콘 (좌상단)
        self.stage_label = Text(
            parent=self, text='', position=(-0.85, 0.47), scale=1.0,
        )
        self.life_icons = [
            Entity(
                parent=self,
                model='circle',
                color=color.rgb(1.0, 0.25, 0.35),
                scale=config.HUD_LIVES_ICON_SIZE,
                position=(-0.84 + i * 0.035, 0.41),
            )
            for i in range(config.HUD_LIVES_MAX_ICONS)
        ]

    def update(self):
        hp_ratio = self.player.hp / self.player.max_hp
        self.hp_fill.scale_x = config.HUD_HP_BAR_WIDTH * hp_ratio

        dash_ratio = self.player.dash_cooldown_ratio
        self.dash_fill.scale_x = config.HUD_DASH_BAR_WIDTH * dash_ratio
        self.dash_fill.color = color.cyan if dash_ratio >= 1 else color.orange

        sm = self.stage_manager
        self.stage_label.text = f'STAGE {sm.stage}/{config.STAGE_COUNT}'
        for i, icon in enumerate(self.life_icons):
            icon.enabled = i < sm.lives

        boss_alive = bool(sm.bosses)
        self.boss_bg.enabled = boss_alive
        self.boss_fill.enabled = boss_alive
        self.boss_name_label.enabled = boss_alive
        if boss_alive:
            self.boss_name_label.text = sm.boss_label
            self.boss_fill.scale_x = config.HUD_BOSS_BAR_WIDTH * sm.boss_hp_ratio
