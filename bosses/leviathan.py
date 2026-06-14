"""보스 9: 심해어 리바이어던 — 잠수 출몰형. 얕은 물이 깔린 원형 아레나.

기본 ① 수중 잠행 후 돌진 (수면 융기 예고가 플레이어를 쫓다가 그 자리에서 출현)
기본 ② 물기둥 탄막 (방사형 웨이브)
후반: 해일 (아레나 절반 휩쓸기), 소용돌이 (끌어당김 + 지속 피해)
"""

import random

from ursina import Entity, Vec3, color, destroy

import config
import fx
from arena import GATE_DIRECTIONS
from boss_base import AttackPattern, BossBase
from bosses.common import GroundHazard, RadialVolley, horizontal_distance


class SubmergeRush(AttackPattern):
    """잠행 후 돌진: 잠수(무적) → 융기 예고가 플레이어 추적 → 출현 폭발."""

    name = 'submerge_rush'
    recovery = config.LEVIA_RUSH_RECOVERY

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        boss.hittable = False          # 잠수 중에는 맞지 않는다
        boss.body.enabled = False
        fx.play_sound('dive')          # 수중 잠행
        fx.burst(boss.ground_position + Vec3(0, 0.3, 0), color.cyan, count=8, speed=5)
        self.point = Vec3(boss.player.world_position)
        self.disc = boss.spawn_telegraph_disc(self.point, config.LEVIA_RUSH_RADIUS)

    def update_telegraph(self, boss, dt):
        if boss.aim_locked:  # 출현 직전: 위치 확정 (회피 시간 보장)
            return
        # 융기 예고가 플레이어를 천천히 쫓는다
        target = boss.player.world_position
        to_target = Vec3(target.x - self.point.x, 0, target.z - self.point.z)
        if to_target.length() > 0.1:
            speed = boss.move_speed * boss.speed_mult
            if boss.weakened:
                speed *= config.BOSS_WEAKEN_SPEED_MULT
            self.point += to_target.normalized() * speed * dt
        if self.disc:
            self.disc.position = Vec3(self.point.x, 0.06, self.point.z)

    def begin_execute(self, boss):
        self.cleanup(boss)
        point = boss.arena.clamp_inside(Vec3(self.point), boss.hit_radius)
        boss.position = Vec3(point.x, boss.hit_radius, point.z)
        boss.hittable = True
        boss.body.enabled = True
        fx.burst(boss.world_position, color.rgb(0.4, 0.8, 1.0), count=12, speed=10)
        fx.play_sound('splash')
        player = boss.player
        if player.enabled and horizontal_distance(
                player.world_position, point) <= config.LEVIA_RUSH_RADIUS + config.PLAYER_RADIUS:
            player.take_damage(config.LEVIA_RUSH_DAMAGE)

    def cleanup(self, boss):
        boss.hittable = True
        boss.body.enabled = True
        if self.disc:
            destroy(self.disc)
            self.disc = None


class TidalWave(AttackPattern):
    """후반: 해일 — 아레나 절반을 휩쓴다."""

    name = 'tidal_wave'
    telegraph_time = config.LEVIA_WAVE_TELEGRAPH
    recovery = config.LEVIA_WAVE_RECOVERY
    late_only = True

    def __init__(self):
        self.marker = None

    def begin_telegraph(self, boss):
        self.unit = GATE_DIRECTIONS[random.choice(list(GATE_DIRECTIONS))]
        half = boss.arena.inner_half
        # 해일이 덮칠 절반을 표시
        self.marker = Entity(
            model='quad', rotation_x=90, unlit=True,
            position=Vec3(self.unit.x * half / 2, 0.05, self.unit.z * half / 2),
            rotation_y=0 if abs(self.unit.z) > 0 else 90,
            scale=(half * 2, half),
            color=color.rgba(0.2, 0.6, 1.0, 0.3),
        )

    def begin_execute(self, boss):
        fx.play_sound('wave')
        player = boss.player
        pos = player.world_position
        if player.enabled and (pos.x * self.unit.x + pos.z * self.unit.z) > 0:
            player.take_damage(config.LEVIA_WAVE_DAMAGE)
            fx.burst(pos + Vec3(0, 1, 0), color.rgb(0.3, 0.7, 1.0), count=8, speed=8)
        self.cleanup(boss)

    def cleanup(self, boss):
        if self.marker:
            destroy(self.marker)
            self.marker = None


class Vortex(AttackPattern):
    """후반: 소용돌이 — 플레이어를 끌어당기며 지속 피해."""

    name = 'vortex'
    recovery = config.LEVIA_VORTEX_RECOVERY
    late_only = True

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        self.point = Vec3(boss.player.world_position)
        self.disc = boss.spawn_telegraph_disc(self.point, config.LEVIA_VORTEX_RADIUS)

    def begin_execute(self, boss):
        self.cleanup(boss)
        GroundHazard(
            self.point, config.LEVIA_VORTEX_RADIUS, config.LEVIA_VORTEX_DURATION,
            boss.player, color.rgba(0.15, 0.4, 0.9, 0.4),
            dps=config.LEVIA_VORTEX_DPS, pull_speed=config.LEVIA_VORTEX_PULL,
            parent=boss.hazard_parent,
        )
        fx.play_sound('vortex')

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class Leviathan(BossBase):
    boss_name = '리바이어던'
    arena_shape = 'circle'
    arena_water = True

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.LEVIA_RADIUS, color.rgb(0.15, 0.45, 0.5))
        self.body.scale_z = config.LEVIA_RADIUS * 3.6  # 긴 몸통
        self.move_speed = config.LEVIA_MOVE_SPEED
        self.hittable = True
        Entity(  # 등지느러미
            parent=self, model='cube', color=color.rgb(0.1, 0.3, 0.35),
            scale=(0.2, 1.4, 1.6), position=(0, config.LEVIA_RADIUS * 0.8, 0),
        )

        self.register_pattern(SubmergeRush())
        self.register_pattern(RadialVolley(
            'water_columns', config.LEVIA_COLUMN_BULLETS, config.LEVIA_COLUMN_DAMAGE,
            config.LEVIA_COLUMN_SPEED, config.LEVIA_COLUMN_RECOVERY,
            waves=config.LEVIA_COLUMN_WAVES, wave_delay=config.LEVIA_COLUMN_WAVE_DELAY,
            fire_sound='water',
        ))
        self.register_pattern(TidalWave())
        self.register_pattern(Vortex())
