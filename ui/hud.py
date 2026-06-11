"""HUD: 크로스헤어, 플레이어 HP 바, 대시 쿨다운,
보스 HP 바(상단, 보스 이름), 목숨 아이콘, 스테이지 번호, 골드,
탈출 장치 게이지 / 탈출 카운트다운 / 탈출구 방향 화살표."""

import math

from ursina import Entity, Mesh, Text, Vec3, camera, color

import config


class HUD(Entity):
    def __init__(self, player, stage_manager, economy, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)
        self.player = player
        self.stage_manager = stage_manager
        self.economy = economy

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

        # 골드 (우하단)
        self.gold_label = Text(
            parent=self, text='', origin=(0.5, 0), position=(0.85, -0.42), scale=1.0,
            color=color.yellow,
        )

        # 탈출 장치 게이지 (크로스헤어 아래) + 안내
        self.escape_hint = Text(
            parent=self, text='HOLD [E] TO ESCAPE', origin=(0, 0), position=(0, -0.08),
            scale=0.8, enabled=False,
        )
        gauge_y = -0.13
        self.escape_bg = Entity(
            parent=self, model='quad', color=color.rgba(0, 0, 0, 0.6),
            origin=(-0.5, 0), position=(-config.HUD_ESCAPE_BAR_WIDTH / 2, gauge_y),
            scale=(config.HUD_ESCAPE_BAR_WIDTH, config.HUD_ESCAPE_BAR_HEIGHT),
            enabled=False,
        )
        self.escape_fill = Entity(
            parent=self, model='quad', color=color.cyan,
            origin=(-0.5, 0), position=(-config.HUD_ESCAPE_BAR_WIDTH / 2, gauge_y, -0.1),
            scale=(config.HUD_ESCAPE_BAR_WIDTH, config.HUD_ESCAPE_BAR_HEIGHT),
            enabled=False,
        )

        # 탈출 카운트다운 (보스 바 아래)
        self.escape_timer_label = Text(
            parent=self, text='', origin=(0, 0), position=(0, 0.37), scale=1.2,
            color=color.rgb(0.3, 1.0, 0.6), enabled=False,
        )

        # 탈출구 방향 화살표 (화면 가장자리)
        self.gate_arrow = Entity(
            parent=self,
            model=Mesh(
                vertices=[Vec3(0, 0.5, 0), Vec3(-0.35, -0.5, 0), Vec3(0.35, -0.5, 0)],
                mode='triangle',
            ),
            color=color.rgb(0.3, 1.0, 0.6),
            scale=0.05,
            enabled=False,
        )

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

        self.gold_label.text = f'GOLD {self.economy.display_gold}'

        # 탈출 장치 게이지 / 안내
        self.escape_hint.enabled = sm.player_near_device
        charging = sm.escape_charge > 0
        self.escape_bg.enabled = charging
        self.escape_fill.enabled = charging
        if charging:
            self.escape_fill.scale_x = config.HUD_ESCAPE_BAR_WIDTH * sm.escape_charge_ratio

        # 탈출 카운트다운 + 탈출구 방향 화살표
        self.escape_timer_label.enabled = sm.escape_active
        self.gate_arrow.enabled = sm.escape_active
        if sm.escape_active:
            self.escape_timer_label.text = f'ESCAPE {max(0.0, sm.escape_time_left):.1f}s'
            to_gate = sm.gate_world_position - self.player.world_position
            bearing = math.degrees(math.atan2(to_gate.x, to_gate.z))
            relative = bearing - camera.world_rotation_y
            rad = math.radians(relative)
            self.gate_arrow.rotation_z = relative
            self.gate_arrow.position = (
                math.sin(rad) * config.HUD_ARROW_RADIUS_X,
                math.cos(rad) * config.HUD_ARROW_RADIUS_Y,
            )
