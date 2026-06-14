"""보스 7: 거울 인형 — 플레이어 모방 도플갱어.

기본 ① 플레이어 사격 패턴 카피 (공격력/연사 속도/산탄 여부 복제)
기본 ② 순간이동 (플레이어 주변으로)
후반: 분신 2체 — 가짜는 1발에 소멸, 진짜만 HP 보유
"""

import math
import random

from ursina import Entity, Vec3, color, destroy

import config
import fx
from boss_base import AttackPattern, BossBase
from bosses.common import Minion


class CopyFire(AttackPattern):
    """플레이어의 현재 공격력·공격 속도·산탄 여부를 복제해 되쏜다."""

    name = 'copy_fire'
    recovery = config.MIRROR_COPY_RECOVERY

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        boss.face_player()
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.0)

    def begin_execute(self, boss):
        self.cleanup(boss)
        self.elapsed = 0.0
        self._timer = 0.0

    def update_execute(self, boss, dt):
        self.elapsed += dt
        self._timer -= dt
        if self._timer <= 0:
            # 플레이어의 업그레이드를 복제하지 않는다: 기본 대미지 + 절반 연사 단발
            fx.play_sound('shoot')
            damage = config.PLAYER_DAMAGE * config.MIRROR_COPY_DAMAGE_MULT
            boss.fire_bullet(boss.muzzle_position, boss.aim_at_player(), damage,
                             speed=config.MIRROR_COPY_BULLET_SPEED)
            self._timer = 1.0 / (config.PLAYER_FIRE_RATE * config.MIRROR_COPY_FIRE_RATE_MULT)
        return self.elapsed >= config.MIRROR_COPY_DURATION

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class Teleport(AttackPattern):
    """순간이동: 사라졌다가 플레이어 주변에 나타난다."""

    name = 'teleport'
    recovery = config.MIRROR_TELEPORT_RECOVERY

    def __init__(self):
        self.disc = None

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.0)

    def begin_execute(self, boss):
        self.cleanup(boss)
        fx.burst(boss.world_position, color.cyan, count=8, speed=6)
        angle = random.uniform(0, 2 * math.pi)
        offset = Vec3(math.cos(angle), 0, math.sin(angle)) * config.MIRROR_TELEPORT_RANGE
        point = boss.arena.clamp_inside(
            boss.player.world_position + offset, boss.hit_radius)
        boss.position = Vec3(point.x, boss.hit_radius, point.z)
        fx.burst(boss.world_position, color.cyan, count=8, speed=6)
        fx.play_sound('teleport')

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class MirrorClone(Minion):
    """가짜 분신: 1발에 소멸. 외형은 본체와 동일."""

    def __init__(self, boss, position):
        super().__init__(boss, position, config.MIRROR_CLONE_HP,
                         config.MIRROR_RADIUS, color.rgba(0.5, 0.8, 1.0, 0.9))
        _decorate_doll(self, config.MIRROR_RADIUS)


class SpawnClones(AttackPattern):
    """후반: 분신 소환 + 본체와 위치 섞기."""

    name = 'spawn_clones'
    recovery = config.MIRROR_CLONE_RECOVERY
    late_only = True

    def __init__(self):
        self.disc = None

    def is_available(self, boss):
        return super().is_available(boss) and not boss.minions

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.5)

    def begin_execute(self, boss):
        self.cleanup(boss)
        # 본체+분신이 설 위치를 만들고 본체를 그중 한 곳으로 이동 (누가 진짜인지 숨김)
        slots = []
        for i in range(config.MIRROR_CLONE_COUNT + 1):
            angle = 2 * math.pi * i / (config.MIRROR_CLONE_COUNT + 1)
            offset = (Vec3(math.cos(angle), 0, math.sin(angle))
                      * config.MIRROR_CLONE_SPACING)
            point = boss.arena.clamp_inside(
                boss.ground_position + offset, boss.hit_radius)
            slots.append(Vec3(point.x, 0, point.z))
        random.shuffle(slots)
        boss.position = Vec3(slots[0].x, boss.hit_radius, slots[0].z)
        for slot in slots[1:]:
            MirrorClone(boss, slot)
        fx.burst(boss.world_position, color.cyan, count=10, speed=7)
        fx.play_sound('summon')

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


def _decorate_doll(entity, radius):
    """플레이어를 닮은 인형 외형 (몸통 + 머리)."""
    Entity(
        parent=entity, model='cube', color=color.azure,
        scale=(0.8, 1.3, 0.6), position=(0, radius * 0.1, 0),
    )
    Entity(
        parent=entity, model='cube', color=color.cyan,
        scale=(0.5, 0.4, 0.5), position=(0, radius * 0.1 + 0.9, 0),
    )


class MirrorDoll(BossBase):
    boss_name = '거울 인형'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.MIRROR_RADIUS, color.rgba(0.5, 0.8, 1.0, 0.55))
        self.move_speed = config.MIRROR_MOVE_SPEED
        self.contact_damage = 0   # 거울 인형은 피격 대미지 없음 (카피 사격도 0)
        _decorate_doll(self, config.MIRROR_RADIUS)

        self.register_pattern(CopyFire())
        self.register_pattern(Teleport())
        self.register_pattern(SpawnClones())
