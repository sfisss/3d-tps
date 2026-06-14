"""보스 10: 시계탑 수호자 — 시간 조작형. 원형 아레나.

기본 ① 느리고 거대한 탄막 (밀도 압박, 다중 웨이브)
기본 ② 시간 가속·감속 구역 (구역 내 플레이어·탄 속도 변화)
후반: 탄막 정지 → 일제 재가속
"""

import random

from ursina import Entity, Vec3, color, destroy

import config
import fx
from boss_base import AttackPattern, BossBase
from bosses.common import RadialVolley, TimeZone


class TimeZones(AttackPattern):
    """시간 구역 생성: 감속 구역은 플레이어 발밑, 가속 구역은 임의 지점."""

    name = 'time_zones'
    recovery = config.CLOCK_ZONE_RECOVERY

    def __init__(self):
        self.discs = []
        self.points = []

    def begin_telegraph(self, boss):
        bound = boss.arena.inner_half - config.CLOCK_ZONE_RADIUS
        slow_point = Vec3(boss.player.world_position)
        haste_point = Vec3(random.uniform(-bound, bound), 0,
                           random.uniform(-bound, bound))
        self.points = [
            (boss.arena.clamp_inside(slow_point, 1.0), config.CLOCK_ZONE_SLOW),
            (boss.arena.clamp_inside(haste_point, 1.0), config.CLOCK_ZONE_HASTE),
        ]
        self.discs = [
            boss.spawn_telegraph_disc(Vec3(p.x, 0, p.z), config.CLOCK_ZONE_RADIUS)
            for p, _ in self.points
        ]

    def begin_execute(self, boss):
        self.cleanup(boss)
        for point, factor in self.points:
            TimeZone(
                boss.bullet_pool, boss.player, Vec3(point.x, 0, point.z),
                config.CLOCK_ZONE_RADIUS, factor, config.CLOCK_ZONE_DURATION,
                parent=boss.hazard_parent,
            )
            # 가속 구역은 windup, 감속 구역은 winddown
            fx.play_sound('time_haste' if factor >= 1.0 else 'time_slow')

    def cleanup(self, boss):
        for disc in self.discs:
            destroy(disc)
        self.discs = []


class ClockworkGuardian(BossBase):
    boss_name = '시계탑 수호자'
    arena_shape = 'circle'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.CLOCK_RADIUS, color.rgb(0.75, 0.6, 0.25))
        self.move_speed = config.CLOCK_MOVE_SPEED
        Entity(  # 시계 침
            parent=self, model='cube', color=color.rgb(0.2, 0.15, 0.05),
            scale=(0.15, 1.6, 0.15), position=(0, 0.4, -config.CLOCK_RADIUS * 0.9),
            rotation_z=30,
        )
        Entity(
            parent=self, model='cube', color=color.rgb(0.2, 0.15, 0.05),
            scale=(0.15, 1.1, 0.15), position=(0, 0.3, -config.CLOCK_RADIUS * 0.9),
            rotation_z=-60,
        )

        # 기본: 느리고 거대한 탄막 / 후반: 같은 탄막이 정지 → 일제 재가속
        self.register_pattern(RadialVolley(
            'giant_barrage', config.CLOCK_BARRAGE_BULLETS, config.CLOCK_BARRAGE_DAMAGE,
            config.CLOCK_BARRAGE_SPEED, config.CLOCK_BARRAGE_RECOVERY,
            waves=config.CLOCK_BARRAGE_WAVES,
            wave_delay=config.CLOCK_BARRAGE_WAVE_DELAY,
            bullet_radius=config.CLOCK_BARRAGE_BULLET_RADIUS,
            spin=config.CLOCK_BARRAGE_SPIN,
        ))
        self.register_pattern(TimeZones())
        self.register_pattern(RadialVolley(
            'frozen_barrage', config.CLOCK_BARRAGE_BULLETS, config.CLOCK_BARRAGE_DAMAGE,
            config.CLOCK_BARRAGE_SPEED, config.CLOCK_BARRAGE_RECOVERY,
            waves=config.CLOCK_BARRAGE_WAVES,
            wave_delay=config.CLOCK_BARRAGE_WAVE_DELAY,
            bullet_radius=config.CLOCK_BARRAGE_BULLET_RADIUS,
            spin=config.CLOCK_BARRAGE_SPIN,
            freeze=(config.CLOCK_FREEZE_AFTER, config.CLOCK_FREEZE_DURATION),
            late_only=True,
        ))
