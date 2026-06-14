"""보스 8: 대장장이 골렘 — 느리고 묵직한 광역형.

기본 ① 지면 충격파 (링 확산 — 링에 닿으면 피해)
기본 ② 용암 분출 (지점 경고 후 폭발 + 잔류 용암 장판)
후반: 분노 모드 — HP 30% 이하 시 공격 속도 1.5배 + 충격파 2연속
"""

import math

from ursina import Entity, Mesh, Vec3, color, destroy, time

import config
import fx
from boss_base import AttackPattern, BossBase
from bosses.common import GroundHazard, MultiStrike, horizontal_distance


class ShockwaveRing(Entity):
    """확산하는 충격파 링: 링 띠에 닿은 플레이어에게 1회 피해."""

    def __init__(self, origin, player, speed, **kwargs):
        segments = 48
        vertices = [
            Vec3(math.cos(2 * math.pi * i / segments), 0,
                 math.sin(2 * math.pi * i / segments))
            for i in range(segments + 1)
        ]
        super().__init__(
            model=Mesh(vertices=vertices, mode='line', thickness=4),
            position=Vec3(origin.x, 0.15, origin.z),
            color=color.orange, unlit=True, scale=0.1, **kwargs,
        )
        self.player = player
        self.speed = speed
        self.radius = 0.1
        self.hit_done = False

    def update(self):
        self.radius += self.speed * time.dt
        self.scale = self.radius
        if self.radius >= config.GOLEM_WAVE_MAX_RADIUS:
            destroy(self)
            return
        if self.hit_done or not self.player.enabled:
            return
        distance = horizontal_distance(self.player.world_position, self.world_position)
        if abs(distance - self.radius) <= config.GOLEM_WAVE_BAND / 2 + config.PLAYER_RADIUS:
            self.player.take_damage(config.GOLEM_WAVE_DAMAGE)
            self.hit_done = True


class Shockwave(AttackPattern):
    """지면 충격파. 분노 모드에서는 2연속으로 내보낸다."""

    name = 'shockwave'
    recovery = config.GOLEM_WAVE_RECOVERY

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.5)

    def begin_execute(self, boss):
        self.cleanup(boss)
        self._remaining = 2 if getattr(boss, 'raged', False) else 1
        self._timer = 0.0

    def update_execute(self, boss, dt):
        self._timer -= dt
        if self._timer <= 0 and self._remaining > 0:
            ShockwaveRing(boss.ground_position, boss.player,
                          config.GOLEM_WAVE_SPEED * boss.speed_mult)
            fx.play_sound('shockwave')
            self._remaining -= 1
            self._timer = config.GOLEM_WAVE_CHAIN_DELAY
        return self._remaining <= 0

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class ForgeGolem(BossBase):
    boss_name = '대장장이 골렘'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.GOLEM_RADIUS, color.rgb(0.45, 0.3, 0.2))
        self.move_speed = config.GOLEM_MOVE_SPEED
        self.raged = False
        Entity(  # 용광로 코어
            parent=self, model='sphere', color=color.rgb(1.0, 0.5, 0.1), unlit=True,
            scale=config.GOLEM_RADIUS * 0.7,
            position=(0, 0, config.GOLEM_RADIUS * 0.6),
        )
        for side in (-1, 1):  # 주먹
            Entity(
                parent=self, model='cube', color=color.rgb(0.3, 0.2, 0.15),
                scale=(1.2, 1.2, 1.2),
                position=(side * config.GOLEM_RADIUS * 1.1, -config.GOLEM_RADIUS * 0.3, 0),
            )

        def lava_pool(boss, point):
            GroundHazard(
                point, config.GOLEM_LAVA_RADIUS, config.GOLEM_LAVA_DURATION,
                boss.player, color.rgba(1.0, 0.4, 0.05, 0.55),
                dps=config.GOLEM_LAVA_DPS, parent=boss.hazard_parent,
            )

        self.register_pattern(Shockwave())
        self.register_pattern(MultiStrike(
            'lava_burst', config.GOLEM_LAVA_COUNT, config.GOLEM_LAVA_RADIUS,
            config.GOLEM_LAVA_DAMAGE, config.GOLEM_LAVA_RECOVERY,
            config.GOLEM_LAVA_SPREAD, hazard_factory=lava_pool,
            strike_tint=color.rgb(1.0, 0.4, 0.05),
            telegraph_sound='lava_warn', strike_sound='lava',
        ))

    def on_damaged(self):
        # 후반: HP 30% 이하 분노 모드 — 공속 1.5배 (+충격파 2연속)
        if (not self.raged and self.late_patterns_enabled
                and self.hp <= self.max_hp * config.GOLEM_RAGE_HP_RATIO):
            self.raged = True
            self.bonus_attack_speed = config.GOLEM_RAGE_SPEED_MULT
            self.body.color = color.rgb(0.7, 0.2, 0.1)
            fx.burst(self.world_position, color.red, count=12, speed=8)
            fx.play_sound('rage')
