"""보스 5: 뇌운 드래곤 — 공중 체공형 (접촉 피해 없음, 공중에서 폭격).

기본 ① 낙뢰 범위 폭격 (지점 경고 후 낙뢰)
기본 ② 브레스 직선 탄막 (조준 연사)
후반: 전역 낙뢰 폭풍 — 안전지대 1곳만 남는다
"""

import random

from ursina import Entity, Vec3, color, destroy

import config
import fx
from boss_base import AttackPattern, BossBase
from bosses.common import AimedBurst, MultiStrike, horizontal_distance


class GlobalStorm(AttackPattern):
    """후반: 전역 낙뢰 — 안전지대(초록 원) 밖 전체 피해."""

    name = 'global_storm'
    telegraph_time = config.DRAGON_STORM_TELEGRAPH
    recovery = config.DRAGON_STORM_RECOVERY
    late_only = True

    def __init__(self):
        self.danger = None
        self.safe_marker = None

    def begin_telegraph(self, boss):
        fx.play_sound('thunder')  # 전역 낙뢰 차징 경고
        bound = boss.arena.inner_half - config.DRAGON_STORM_SAFE_RADIUS - 1
        self.safe_point = Vec3(random.uniform(-bound, bound), 0,
                               random.uniform(-bound, bound))
        self.safe_point = boss.arena.clamp_inside(
            self.safe_point, config.DRAGON_STORM_SAFE_RADIUS)
        # 전역 위험 표시 + 안전지대 표시
        self.danger = Entity(
            model='circle', rotation_x=90,
            position=(0, 0.05, 0), scale=boss.arena.inner_half * 2,
            color=color.rgba(1.0, 0.3, 0.2, 0.18), unlit=True,
        )
        self.safe_marker = Entity(
            model='circle', rotation_x=90,
            position=Vec3(self.safe_point.x, 0.07, self.safe_point.z),
            scale=config.DRAGON_STORM_SAFE_RADIUS * 2,
            color=color.rgba(0.3, 1.0, 0.5, 0.45), unlit=True,
        )

    def begin_execute(self, boss):
        self.cleanup(boss)
        for _ in range(8):  # 낙뢰 연출
            bound = boss.arena.inner_half - 2
            point = Vec3(random.uniform(-bound, bound), 0.5,
                         random.uniform(-bound, bound))
            fx.burst(point, color.rgb(1.0, 1.0, 0.5), count=5, speed=10)
        fx.play_sound('lightning')  # 낙뢰 낙하
        player = boss.player
        if player.enabled and horizontal_distance(
                player.world_position, self.safe_point) > config.DRAGON_STORM_SAFE_RADIUS:
            player.take_damage(config.DRAGON_STORM_DAMAGE)

    def cleanup(self, boss):
        for entity in (self.danger, self.safe_marker):
            if entity:
                destroy(entity)
        self.danger = None
        self.safe_marker = None


class StormDragon(BossBase):
    boss_name = '뇌운 드래곤'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.DRAGON_RADIUS, color.rgb(0.35, 0.4, 0.6),
                        height=config.DRAGON_FLY_HEIGHT)
        self.body.scale_z = config.DRAGON_RADIUS * 3.2  # 길쭉한 몸통
        self.move_speed = config.DRAGON_MOVE_SPEED
        for side in (-1, 1):  # 날개
            Entity(
                parent=self, model='quad', double_sided=True,
                color=color.rgba(0.5, 0.55, 0.8, 0.8),
                scale=(2.6, 1.4), rotation_x=90,
                position=(side * config.DRAGON_RADIUS * 1.3, 0.3, 0),
            )

        def bolt_hazard(boss, point):
            fx.burst(point + Vec3(0, 1, 0), color.rgb(1.0, 1.0, 0.5), count=6, speed=12)

        self.register_pattern(MultiStrike(
            'lightning_bolts', config.DRAGON_BOLT_COUNT, config.DRAGON_BOLT_RADIUS,
            config.DRAGON_BOLT_DAMAGE, config.DRAGON_BOLT_RECOVERY,
            config.DRAGON_BOLT_SPREAD, hazard_factory=bolt_hazard,
            strike_tint=color.rgb(1.0, 1.0, 0.5),
            telegraph_sound='thunder', strike_sound='lightning',
        ))
        self.register_pattern(AimedBurst(
            'breath', config.DRAGON_BREATH_BULLETS, config.DRAGON_BREATH_DAMAGE,
            config.DRAGON_BREATH_SPEED, config.DRAGON_BREATH_RECOVERY,
            interval=config.DRAGON_BREATH_INTERVAL, spread=6, fire_sound='breath',
        ))
        self.register_pattern(GlobalStorm())
