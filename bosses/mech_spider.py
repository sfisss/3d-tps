"""보스 4: 기계 거미 — 벽·천장을 타는 민첩형.

기본 ① 다방향 기관총 탄막 (회전 살포 연사)
기본 ② 거미줄 속박탄 (피격 시 1.5초 이동 불가)
후반: 벽 타기 후 강하 내려찍기, 소형 자폭 거미 소환
"""

import math

from ursina import Entity, Vec3, color, destroy, time

import config
import fx
from boss_base import AttackPattern, BossBase
from bosses.common import (AimedBurst, ArcSlam, Minion, horizontal_distance,
                           yaw_direction)


class MachineGunSpray(AttackPattern):
    """다방향 기관총: 회전하며 사방으로 연사."""

    name = 'machine_gun'
    recovery = config.SPIDER_GUN_RECOVERY

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.2)

    def begin_execute(self, boss):
        self.cleanup(boss)
        fx.play_sound('spider_gun')  # 연사 시작음 (1회 — 탄당 X)
        self._count = max(1, round(config.SPIDER_GUN_BULLETS * boss.density_mult))
        self._fired = 0
        self._timer = 0.0
        self._yaw = 0.0
        self._step = config.SPIDER_GUN_SPREAD / self._count

    def update_execute(self, boss, dt):
        self._timer -= dt
        while self._timer <= 0 and self._fired < self._count:
            boss.fire_bullet(
                boss.muzzle_position, yaw_direction(self._yaw),
                config.SPIDER_GUN_DAMAGE, speed=config.SPIDER_GUN_SPEED)
            self._yaw += self._step * 3.7  # 불규칙 회전 살포
            self._fired += 1
            self._timer += config.SPIDER_GUN_INTERVAL
        return self._fired >= self._count

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class BombSpider(Minion):
    """소형 자폭 거미: 플레이어를 추적, 근접 시 예고 후 자폭."""

    def __init__(self, boss, position):
        super().__init__(boss, position, config.SPIDER_BOMB_HP, 0.5,
                         color.rgb(0.9, 0.4, 0.1))
        self.fuse = -1.0

    def update(self):
        if not self.alive or not self.player.enabled:
            return
        if self.fuse >= 0:
            self.fuse -= time.dt
            self.body.color = (color.white if int(self.fuse * 10) % 2 == 0
                               else color.rgb(0.9, 0.4, 0.1))
            if self.fuse <= 0:
                self._explode()
            return
        to_player = self.player.world_position - self.world_position
        to_player.y = 0
        distance = to_player.length()
        if distance <= config.SPIDER_BOMB_TRIGGER_RANGE:
            self.fuse = config.SPIDER_BOMB_FUSE  # 자폭 예고 (점멸)
            return
        if distance > 0.1:
            step = to_player.normalized() * config.SPIDER_BOMB_SPEED * time.dt
            self.position += step
            self.position = self.boss.arena.clamp_inside(self.position, self.hit_radius)
            self.y = self.hit_radius

    def _explode(self):
        fx.burst(self.world_position, color.orange, count=10, speed=9)
        fx.play_sound('explosion')
        if self.player.enabled and horizontal_distance(
                self.player.world_position, self.world_position) \
                <= config.SPIDER_BOMB_BLAST_RADIUS + config.PLAYER_RADIUS:
            self.player.take_damage(config.SPIDER_BOMB_DAMAGE)
        self.despawn()


class SpawnBombSpiders(AttackPattern):
    """후반: 소형 자폭 거미 소환."""

    name = 'spawn_bombs'
    recovery = config.SPIDER_BOMB_RECOVERY
    late_only = True

    def __init__(self):
        self.disc = None

    def is_available(self, boss):
        return (super().is_available(boss)
                and len(boss.minions) < config.SPIDER_BOMB_COUNT)

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.5)

    def begin_execute(self, boss):
        self.cleanup(boss)
        for i in range(config.SPIDER_BOMB_COUNT):
            angle = 2 * math.pi * i / config.SPIDER_BOMB_COUNT
            offset = Vec3(math.cos(angle), 0, math.sin(angle)) * (boss.hit_radius + 1.0)
            point = boss.arena.clamp_inside(boss.ground_position + offset, 0.5)
            BombSpider(boss, Vec3(point.x, 0, point.z))
        fx.play_sound('summon')

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class MechSpider(BossBase):
    boss_name = '기계 거미'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.SPIDER_RADIUS, color.rgb(0.25, 0.28, 0.32))
        self.move_speed = config.SPIDER_MOVE_SPEED
        for i in range(4):  # 다리 장식
            angle = math.radians(90 * i + 45)
            Entity(
                parent=self, model='cube', color=color.rgb(0.4, 0.42, 0.48),
                scale=(0.2, 0.2, 2.2),
                position=(math.cos(angle) * config.SPIDER_RADIUS,
                          -config.SPIDER_RADIUS * 0.3,
                          math.sin(angle) * config.SPIDER_RADIUS),
                rotation_y=math.degrees(angle),
            )
        Entity(  # 붉은 센서 눈
            parent=self, model='sphere', color=color.red, unlit=True,
            scale=0.4, position=(0, 0.3, config.SPIDER_RADIUS * 0.8),
        )

        def web_root(target):
            if hasattr(target, 'apply_root'):
                target.apply_root(config.SPIDER_WEB_ROOT_TIME)

        self.register_pattern(MachineGunSpray())
        self.register_pattern(AimedBurst(
            'web_shot', 1, config.SPIDER_WEB_DAMAGE, config.SPIDER_WEB_SPEED,
            config.SPIDER_WEB_RECOVERY, fan=True,
            bullet_radius=config.SPIDER_WEB_BULLET_RADIUS, hit_effect=web_root,
            fire_sound='web_shot',
        ))
        self.register_pattern(ArcSlam(
            'wall_dive', config.SPIDER_DIVE_DAMAGE, config.SPIDER_DIVE_RADIUS,
            config.SPIDER_DIVE_AIRTIME, config.SPIDER_DIVE_HEIGHT,
            config.SPIDER_DIVE_RECOVERY, late_only=True,
        ))
        self.register_pattern(SpawnBombSpiders())
