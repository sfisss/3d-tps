"""보스 3: 크리스탈 고르곤 — 결정체 소환 마법형.

기본 ① 유도 수정탄 (플레이어를 선회 추적하는 수정 투사체)
기본 ② 조준 후 레이저 빔 (예고 중 플레이어 추적, 발사 순간 고정)
후반: 회전 레이저 (아레나를 도는 빔), 수정탄이 만료 시 분열
"""

import math

from ursina import Entity, Vec3, color, destroy

import config
import fx
from boss_base import AttackPattern, BossBase
from bosses.common import (BeamVisual, TelegraphLine, line_hits_player, yaw_to,
                           yaw_direction)


class HomingCrystals(AttackPattern):
    """유도 수정탄. 후반에는 만료 시 분열탄을 흩뿌린다."""

    name = 'homing_crystals'
    recovery = config.GORGON_CRYSTAL_RECOVERY

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.2)

    def begin_execute(self, boss):
        self.cleanup(boss)
        fx.play_sound('crystal_shot')
        count = max(1, round(config.GORGON_CRYSTAL_COUNT * boss.density_mult))
        split = config.GORGON_SPLIT_COUNT if boss.late_patterns_enabled else 0
        for i in range(count):
            yaw = 360 * i / count
            boss.fire_bullet(
                boss.muzzle_position, yaw_direction(yaw),
                config.GORGON_CRYSTAL_DAMAGE,
                speed=config.GORGON_CRYSTAL_SPEED,
                homing_target=boss.player,
                turn_rate=config.GORGON_CRYSTAL_TURN_RATE,
                split_count=split,
                split_damage=config.GORGON_CRYSTAL_DAMAGE * config.GORGON_SPLIT_DAMAGE_MULT,
            )

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class AimedLaser(AttackPattern):
    """조준 레이저: 예고 선이 플레이어를 따라가다 발사 순간 고정된다."""

    name = 'aimed_laser'
    telegraph_time = config.GORGON_LASER_CHARGE
    recovery = config.GORGON_LASER_RECOVERY

    def __init__(self):
        self.line = None

    def begin_telegraph(self, boss):
        fx.play_sound('laser_charge')  # 레이저 차징
        self.yaw = yaw_to(boss.ground_position, boss.player.world_position)
        self.line = TelegraphLine(
            boss.ground_position, self.yaw, config.GORGON_LASER_RANGE,
            config.GORGON_LASER_WIDTH, self.telegraph_time)

    def update_telegraph(self, boss, dt):
        if boss.aim_locked:  # 발동 전 마지막 구간: 방향 확정 (회피 시간 보장)
            if self.line:
                self.line.lock()
            return
        self.yaw = yaw_to(boss.ground_position, boss.player.world_position)
        if self.line:
            self.line.position = Vec3(boss.x, 0.06, boss.z)
            self.line.aim(self.yaw)
        boss.face_player()

    def begin_execute(self, boss):
        self.cleanup(boss)
        fx.play_sound('laser_fire')
        origin = boss.ground_position
        BeamVisual(origin, self.yaw, config.GORGON_LASER_RANGE,
                   config.GORGON_LASER_WIDTH)
        if boss.player.enabled and line_hits_player(
                origin, self.yaw, config.GORGON_LASER_RANGE,
                config.GORGON_LASER_WIDTH, boss.player):
            boss.player.take_damage(config.GORGON_LASER_DAMAGE)

    def cleanup(self, boss):
        if self.line:
            destroy(self.line)
            self.line = None


class SweepLaser(AttackPattern):
    """후반: 아레나를 도는 회전 레이저. 빔에 닿으면 틱 피해."""

    name = 'sweep_laser'
    recovery = config.GORGON_SWEEP_RECOVERY
    late_only = True

    def __init__(self):
        self.line = None
        self.beam = None

    def begin_telegraph(self, boss):
        self.yaw = yaw_to(boss.ground_position, boss.player.world_position)
        self.line = TelegraphLine(
            boss.ground_position, self.yaw, config.GORGON_LASER_RANGE,
            config.GORGON_LASER_WIDTH, self.telegraph_time)

    def begin_execute(self, boss):
        if self.line:
            destroy(self.line)
            self.line = None
        fx.play_sound('laser_fire')
        self.elapsed = 0.0
        self._tick = 0.0
        self.beam = Entity(position=Vec3(boss.x, 0.1, boss.z), rotation_y=self.yaw)
        Entity(
            parent=self.beam, model='quad', rotation_x=90,
            position=(0, 0, config.GORGON_LASER_RANGE / 2),
            scale=(config.GORGON_LASER_WIDTH, config.GORGON_LASER_RANGE),
            color=color.rgba(1.0, 0.85, 0.3, 0.7), unlit=True,
        )

    def update_execute(self, boss, dt):
        self.elapsed += dt
        self._tick -= dt
        self.yaw += config.GORGON_SWEEP_TURN * boss.speed_mult * dt
        self.beam.position = Vec3(boss.x, 0.1, boss.z)
        self.beam.rotation_y = self.yaw
        if self._tick <= 0 and boss.player.enabled and line_hits_player(
                boss.ground_position, self.yaw, config.GORGON_LASER_RANGE,
                config.GORGON_LASER_WIDTH, boss.player):
            boss.player.take_damage(config.GORGON_SWEEP_TICK_DAMAGE)
            self._tick = config.GORGON_SWEEP_TICK
        return self.elapsed >= config.GORGON_SWEEP_DURATION

    def cleanup(self, boss):
        if self.line:
            destroy(self.line)
            self.line = None
        if self.beam:
            destroy(self.beam)
            self.beam = None


class CrystalGorgon(BossBase):
    boss_name = '크리스탈 고르곤'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.GORGON_RADIUS, color.rgb(0.6, 0.35, 0.85))
        self.move_speed = config.GORGON_MOVE_SPEED
        for i in range(4):  # 수정 가시 장식
            angle = math.radians(90 * i + 45)
            Entity(
                parent=self, model='cube', color=color.rgb(0.8, 0.6, 1.0), unlit=True,
                scale=(0.3, 1.6, 0.3),
                position=(math.cos(angle) * config.GORGON_RADIUS * 0.8,
                          config.GORGON_RADIUS * 0.6,
                          math.sin(angle) * config.GORGON_RADIUS * 0.8),
                rotation_z=20,
            )

        self.register_pattern(HomingCrystals())
        self.register_pattern(AimedLaser())
        self.register_pattern(SweepLaser())
