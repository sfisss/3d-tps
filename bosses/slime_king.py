"""첫 보스: 슬라임 킹 — 물렁한 거대 슬라임.

패턴 ① 점프 후 깔아뭉개기: 착지 지점 장판 경고 → 도약 → 착지 광역 피해.
패턴 ② 점액 장판: 플레이어 주변에 점액 살포 경고 → 점액 생성, 밟으면 감속.
후반 패턴(스테이지 6+): HP 50% 이하에서 중형 슬라임 2체로 분열.
"""

import math
import random

from ursina import Entity, Vec3, color, destroy, lerp, scene, time

import config
import fx
from boss_base import AttackPattern, BossBase


class SlimePuddle(Entity):
    """바닥 점액 장판. 밟은 플레이어의 이동 속도를 낮춘다."""

    def __init__(self, position, player, **kwargs):
        super().__init__(
            model='circle',
            rotation_x=90,
            position=Vec3(position.x, 0.03, position.z),
            scale=config.SLIME_PUDDLE_RADIUS * 2,
            color=color.rgba(0.25, 0.85, 0.3, 0.55),
            unlit=True,
            **kwargs,
        )
        self.player = player
        self.life = config.SLIME_PUDDLE_DURATION

    def update(self):
        self.life -= time.dt
        if self.life <= 0:
            destroy(self)
            return
        if self.life < 1.0:  # 소멸 직전 페이드
            self.alpha = 0.55 * self.life
        to_player = self.player.world_position - self.world_position
        to_player.y = 0
        if self.player.enabled and to_player.length() <= config.SLIME_PUDDLE_RADIUS:
            self.player.apply_slow(config.SLIME_PUDDLE_SLOW_MULT, config.SLIME_SLOW_LINGER)


class JumpSlam(AttackPattern):
    """점프 후 깔아뭉개기 — 착지 위치 장판 경고 후 낙하, 광역 피해."""

    name = 'jump_slam'
    recovery = config.SLIME_JUMP_RECOVERY

    def __init__(self):
        self.disc = None
        self.target = Vec3(0, 0, 0)

    def begin_telegraph(self, boss):
        aim = boss.arena.clamp_inside(Vec3(boss.player.world_position), boss.hit_radius)
        self.target = Vec3(aim.x, 0, aim.z)
        self.disc = boss.spawn_telegraph_disc(self.target, boss.slam_radius)
        boss.squash(0.6)  # 도약 전 몸을 낮추는 자세 예고

    def begin_execute(self, boss):
        self.start = Vec3(boss.position)
        self.end = Vec3(self.target.x, boss.body_radius, self.target.z)
        self.airtime = config.SLIME_JUMP_AIRTIME / boss.speed_mult
        self.elapsed = 0.0
        boss.squash(1.35)  # 도약: 위로 늘어남
        fx.play_sound('slime_jump')

    def update_execute(self, boss, dt):
        self.elapsed += dt
        k = min(1.0, self.elapsed / self.airtime)
        pos = lerp(self.start, self.end, k)
        pos.y += math.sin(math.pi * k) * config.SLIME_JUMP_HEIGHT * boss.size_mult
        boss.position = pos
        if k < 1.0:
            return False
        # 착지: 광역 피해 판정
        fx.play_sound('slime_slam')
        boss.squash(0.7, duration=0.08)
        boss.squash(1.0, duration=0.25)
        player = boss.player
        if player.enabled:
            to_player = player.world_position - self.target
            to_player.y = 0
            if to_player.length() <= boss.slam_radius + config.PLAYER_RADIUS:
                player.take_damage(boss.pattern_damage(config.SLIME_JUMP_DAMAGE))
        return True

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class PuddleSpit(AttackPattern):
    """점액 장판 — 살포 위치 경고 후 점액 생성. 개수는 탄막 밀도 배율 적용."""

    name = 'puddle_spit'
    recovery = config.SLIME_PUDDLE_RECOVERY

    def __init__(self):
        self.discs = []
        self.points = []

    def begin_telegraph(self, boss):
        count = max(1, round(config.SLIME_PUDDLE_COUNT * boss.density_mult))
        self.points = []
        # 1개는 플레이어 발밑, 나머지는 그 주변에 흩뿌린다
        anchor = Vec3(boss.player.world_position)
        for i in range(count):
            point = Vec3(anchor)
            if i > 0:
                angle = random.uniform(0, 2 * math.pi)
                dist = random.uniform(1.5, config.SLIME_PUDDLE_SPREAD)
                point += Vec3(math.cos(angle) * dist, 0, math.sin(angle) * dist)
            point = boss.arena.clamp_inside(point, config.SLIME_PUDDLE_RADIUS)
            self.points.append(Vec3(point.x, 0, point.z))
        self.discs = [
            boss.spawn_telegraph_disc(p, config.SLIME_PUDDLE_RADIUS) for p in self.points
        ]
        boss.squash(1.2)  # 부풀어 오르는 자세 예고

    def begin_execute(self, boss):
        self._clear_discs()
        boss.squash(1.0)
        fx.play_sound('slime_puddle')
        for point in self.points:
            SlimePuddle(point, boss.player, parent=boss.hazard_parent or scene)

    def update_execute(self, boss, dt):
        return True

    def cleanup(self, boss):
        self._clear_discs()

    def _clear_discs(self):
        for disc in self.discs:
            destroy(disc)
        self.discs = []


class SlimeKing(BossBase):
    boss_name = '슬라임 킹'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool,
                 hazard_parent=None, is_mini=False, hp_override=None,
                 on_split=None, **kwargs):
        super().__init__(stage, player, arena, bullet_pool,
                         hazard_parent=hazard_parent, hp_override=hp_override, **kwargs)
        self.is_mini = is_mini
        self.on_split = on_split            # stage_manager가 설정: callable(children)
        self._split_done = is_mini          # 분열체는 재분열하지 않는다

        self.size_mult = config.SLIME_MINI_SCALE if is_mini else 1.0
        self.body_radius = config.SLIME_RADIUS * self.size_mult
        self.hit_radius = self.body_radius
        self.slam_radius = config.SLIME_JUMP_RADIUS * self.size_mult
        self.move_speed = config.SLIME_MOVE_SPEED * (
            config.SLIME_MINI_SPEED_MULT if is_mini else 1.0
        )
        self.y = self.body_radius  # 엔티티 원점 = 몸체 중심 (탄환 구 판정 기준)

        body_color = color.rgba(0.35, 0.85, 0.45, 0.9)
        if is_mini:
            body_color = color.rgba(0.45, 0.9, 0.55, 0.9)
        self.body = Entity(
            parent=self,
            model='sphere',
            color=body_color,
            scale=self.body_radius * 2,
        )
        eye_offset = self.body_radius * 0.45
        self.eyes = [
            Entity(
                parent=self,
                model='sphere',
                color=color.rgb(0.1, 0.15, 0.1),
                scale=self.body_radius * 0.25,
                position=(side * eye_offset, self.body_radius * 0.35, self.body_radius * 0.75),
            )
            for side in (-1, 1)
        ]
        self._bob_time = random.uniform(0, math.pi)

        self.register_pattern(JumpSlam())
        self.register_pattern(PuddleSpit())

    # ── 연출 헬퍼 ─────────────────────────────────────────
    def squash(self, factor, duration=0.15):
        """물렁한 자세 연출: 몸통 세로 스케일 변경 (1.0 = 기본)."""
        self.body.animate_scale_y(self.body_radius * 2 * factor, duration=duration)

    def recover_move(self, dt):
        self.chase_player(dt)
        # 대기 중 출렁이는 아이들 모션
        self._bob_time += dt * 5
        self.body.scale_y = self.body_radius * 2 * (1 + 0.05 * math.sin(self._bob_time))

    def pattern_damage(self, base):
        return base * (config.SLIME_MINI_DAMAGE_MULT if self.is_mini else 1.0)

    # ── 후반 패턴: 분열 ───────────────────────────────────
    def on_damaged(self):
        if (
            not self._split_done
            and self.late_patterns_enabled
            and self.hp <= self.max_hp * config.SLIME_SPLIT_HP_RATIO
        ):
            self.split()

    def split(self):
        """HP 50% 이하: 본체가 사라지고 중형 슬라임 2체로 분열한다."""
        self._split_done = True
        fx.play_sound('slime_split')
        # 분열체 둘 다 본체 최대 HP의 절반으로 동일하게 시작
        child_hp = max(1.0, self.max_hp * config.SLIME_MINI_HP_FRACTION)
        children = []
        for i in range(config.SLIME_MINI_COUNT):
            angle = 2 * math.pi * i / config.SLIME_MINI_COUNT
            offset = Vec3(math.cos(angle), 0, math.sin(angle)) * (self.body_radius + 1.0)
            spawn = self.arena.clamp_inside(
                Vec3(self.x, 0, self.z) + offset, config.SLIME_RADIUS * config.SLIME_MINI_SCALE
            )
            children.append(SlimeKing(
                self.stage, self.player, self.arena, self.bullet_pool,
                hazard_parent=self.hazard_parent,
                is_mini=True,
                hp_override=child_hp,
                position=Vec3(spawn.x, 0, spawn.z),
            ))
        if self.on_split:
            self.on_split(children)
        self.die()  # 본체 퇴장 (on_defeated 통지 → 매니저가 목록에서 제거)
