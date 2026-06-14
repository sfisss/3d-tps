"""보스 공용 빌딩 블록.

- 텔레그래프: TelegraphLine(경로/빔 예고), BeamVisual(발사 연출)
- 장판: GroundHazard(지속 피해/감속/중독/끌어당김/추적), TimeZone(시간 구역)
- 소환물: Minion (처치 시 골드 — 분열체와 동일하게 on_damage_dealt 경유)
- 공용 패턴: MultiStrike(지점 폭격), RadialVolley(방사 탄막),
  AimedBurst(조준 연사/부채꼴), ChargeAttack(직선 돌진), ArcSlam(도약 내려찍기)

모든 패턴은 boss_base.AttackPattern 규약(예고 → 실행)을 따른다.
"""

import math
import random

from ursina import Entity, Vec3, color, destroy, time

import config
import fx
from boss_base import AttackPattern


def horizontal_distance(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.z - b.z) ** 2)


def yaw_to(origin, target):
    """origin → target 수평 방위각 (도)."""
    return math.degrees(math.atan2(target.x - origin.x, target.z - origin.z))


def yaw_direction(yaw_deg):
    rad = math.radians(yaw_deg)
    return Vec3(math.sin(rad), 0, math.cos(rad))


def rotate_y(v, deg):
    rad = math.radians(deg)
    cos, sin = math.cos(rad), math.sin(rad)
    return Vec3(v.x * cos + v.z * sin, v.y, -v.x * sin + v.z * cos)


def line_hits_player(origin, yaw_deg, length, width, player):
    """바닥 기준 직선 구간(폭 width)과 플레이어의 수평 충돌 검사."""
    direction = yaw_direction(yaw_deg)
    to_player = player.world_position - origin
    t = max(0.0, min(length, to_player.x * direction.x + to_player.z * direction.z))
    closest = Vec3(origin.x + direction.x * t, 0, origin.z + direction.z * t)
    return horizontal_distance(player.world_position, closest) <= width / 2 + config.PLAYER_RADIUS


# ── 텔레그래프 / 빔 비주얼 ─────────────────────────────────
class TelegraphLine(Entity):
    """직선 경로 예고: 반투명 띠 + 예고 시간에 맞춰 길어지는 채움 띠."""

    def __init__(self, origin, yaw_deg, length, width, duration, **kwargs):
        super().__init__(position=Vec3(origin.x, 0.06, origin.z),
                         rotation_y=yaw_deg, **kwargs)
        self.length = length
        self.width = width
        self.duration = max(duration, 0.001)
        self.elapsed = 0.0
        self.base = Entity(
            parent=self, model='quad', rotation_x=90,
            position=(0, 0, length / 2), scale=(width, length),
            color=color.rgba(1.0, 0.3, 0.2, 0.22), unlit=True,
        )
        self.fill = Entity(
            parent=self, model='quad', rotation_x=90,
            position=(0, 0.012, 0.005), scale=(width, 0.01),
            color=color.rgba(1.0, 0.45, 0.2, 0.5), unlit=True,
        )

    def update(self):
        self.elapsed += time.dt
        progress = min(1.0, self.elapsed / self.duration)
        filled = max(0.01, self.length * progress)
        self.fill.scale_y = filled
        self.fill.position = Vec3(0, 0.012, filled / 2)

    def aim(self, yaw_deg):
        """예고 중 재조준 (플레이어 추적 레이저 등)."""
        self.rotation_y = yaw_deg

    def lock(self):
        """조준 고정 표시: 방향이 확정됐음을 진한 색으로 알린다."""
        self.base.color = color.rgba(1.0, 0.15, 0.1, 0.45)


class BeamVisual(Entity):
    """발사된 빔/돌진 경로의 짧은 연출. lifetime 후 자동 소멸."""

    def __init__(self, origin, yaw_deg, length, width, lifetime=0.18,
                 tint=color.rgba(1.0, 0.85, 0.3, 0.7), **kwargs):
        super().__init__(position=Vec3(origin.x, 0.1, origin.z),
                         rotation_y=yaw_deg, **kwargs)
        self.life = lifetime
        self.quad = Entity(
            parent=self, model='quad', rotation_x=90,
            position=(0, 0, length / 2), scale=(width, length),
            color=tint, unlit=True,
        )

    def update(self):
        self.life -= time.dt
        if self.life <= 0:
            destroy(self)


# ── 장판 / 시간 구역 ──────────────────────────────────────
class GroundHazard(Entity):
    """잔류 장판: 지속 피해/감속/중독/끌어당김, 선택적으로 플레이어 추적."""

    def __init__(self, position, radius, duration, player, tint,
                 dps=0.0, slow_mult=None, poison=False, pull_speed=0.0,
                 chase_speed=0.0, arena=None, **kwargs):
        super().__init__(
            model='circle', rotation_x=90,
            position=Vec3(position.x, 0.04, position.z),
            scale=radius * 2, color=tint, unlit=True, **kwargs,
        )
        self.radius = radius
        self.player = player
        self.life = duration
        self.duration = duration
        self.dps = dps
        self.slow_mult = slow_mult
        self.poison = poison
        self.pull_speed = pull_speed
        self.chase_speed = chase_speed
        self.arena = arena
        self._tick = 0.0

    def update(self):
        dt = time.dt
        self.life -= dt
        if self.life <= 0:
            destroy(self)
            return
        if self.life < 1.0:  # 소멸 직전 페이드
            self.alpha = max(0.05, self.life * 0.5)

        if self.chase_speed > 0 and self.player.enabled:
            to_player = self.player.world_position - self.world_position
            to_player.y = 0
            if to_player.length() > 0.1:
                step = to_player.normalized() * self.chase_speed * dt
                self.position += Vec3(step.x, 0, step.z)

        if not self.player.enabled:
            return
        inside = horizontal_distance(self.player.world_position,
                                     self.world_position) <= self.radius
        if not inside:
            return
        if self.slow_mult is not None:
            self.player.apply_slow(self.slow_mult, config.HAZARD_SLOW_LINGER)
        if self.poison:
            self.player.apply_poison(config.POISON_DURATION)
        if self.pull_speed > 0:
            to_center = self.world_position - self.player.world_position
            to_center.y = 0
            if to_center.length() > 0.3:
                self.player.position += to_center.normalized() * self.pull_speed * dt
        if self.dps > 0:
            self._tick -= dt
            if self._tick <= 0:
                self.player.take_damage(self.dps * config.HAZARD_TICK_INTERVAL)
                self._tick = config.HAZARD_TICK_INTERVAL


class TimeZone(Entity):
    """시간 가속/감속 구역: 구역 내 플레이어 이동 속도·탄속에 배율 적용."""

    def __init__(self, pool, player, position, radius, factor, duration, **kwargs):
        haste = factor >= 1.0
        tint = (color.rgba(1.0, 0.8, 0.2, 0.3) if haste
                else color.rgba(0.3, 0.5, 1.0, 0.3))
        super().__init__(
            model='circle', rotation_x=90,
            position=Vec3(position.x, 0.05, position.z),
            scale=radius * 2, color=tint, unlit=True, **kwargs,
        )
        self.pool = pool
        self.player = player
        self.radius = radius
        self.factor = factor
        self.life = duration
        pool.time_zones.append(self)
        self.on_destroy = self._unregister

    def _unregister(self):
        if self in self.pool.time_zones:
            self.pool.time_zones.remove(self)

    def update(self):
        self.life -= time.dt
        if self.life <= 0:
            destroy(self)
            return
        if self.player.enabled and horizontal_distance(
                self.player.world_position, self.world_position) <= self.radius:
            self.player.apply_slow(self.factor, config.HAZARD_SLOW_LINGER)


# ── 소환물 ────────────────────────────────────────────────
class Minion(Entity):
    """보스 소환물: 자체 HP, 피격 시 골드(보스의 on_damage_dealt 경유), 처치 가능.

    스테이지 클리어 판정에는 포함되지 않으며 보스가 정리한다.
    """

    def __init__(self, boss, position, hp, radius, tint, **kwargs):
        super().__init__(position=Vec3(position.x, radius, position.z), **kwargs)
        self.boss = boss
        self.player = boss.player
        self.hp = hp
        self.hit_radius = radius
        self.alive = True
        self.body = Entity(parent=self, model='sphere', color=tint, scale=radius * 2)
        boss.bullet_pool.register_target(self, hit_by='player')
        boss.minions.append(self)

    def take_damage(self, amount):
        if not self.alive:
            return
        dealt = min(amount, self.hp)
        self.hp -= dealt
        if self.boss.on_damage_dealt:
            self.boss.on_damage_dealt(dealt)  # 소환물도 골드를 준다
        if self.hp <= 0:
            self.die()

    def die(self):
        fx.burst(self.world_position, color.white, count=6, speed=6)
        fx.play_sound('minion_death')
        self.despawn()

    def despawn(self):
        self.alive = False
        self.boss.bullet_pool.unregister_target(self)
        if self in self.boss.minions:
            self.boss.minions.remove(self)
        destroy(self)


# ── 공용 패턴 ─────────────────────────────────────────────
class MultiStrike(AttackPattern):
    """N개 지점 장판 경고 → 일제 타격. hazard_factory로 잔류 장판을 남긴다."""

    def __init__(self, name, count, radius, damage, recovery, spread,
                 hazard_factory=None, strike_tint=color.white, late_only=False,
                 telegraph_time=None, telegraph_sound=None, strike_sound='strike'):
        self.name = name
        self.count = count
        self.radius = radius
        self.damage = damage
        self.recovery = recovery
        self.spread = spread
        self.hazard_factory = hazard_factory  # callable(boss, point)
        self.strike_tint = strike_tint
        self.late_only = late_only
        if telegraph_time is not None:
            self.telegraph_time = telegraph_time
        self.telegraph_sound = telegraph_sound  # 예고 시작음 (낙뢰 경고 등)
        self.strike_sound = strike_sound        # 타격 발동음
        self.on_strike = None  # callable(boss, points) — 낙뢰 유도 기믹 등 외부 알림
        self.discs = []
        self.points = []

    def begin_telegraph(self, boss):
        if self.telegraph_sound:
            fx.play_sound(self.telegraph_sound)
        anchor = Vec3(boss.player.world_position)
        self.points = []
        for i in range(self.count):
            point = Vec3(anchor)
            if i > 0:
                angle = random.uniform(0, 2 * math.pi)
                dist = random.uniform(1.0, self.spread)
                point += Vec3(math.cos(angle) * dist, 0, math.sin(angle) * dist)
            point = boss.arena.clamp_inside(point, self.radius * 0.5)
            self.points.append(Vec3(point.x, 0, point.z))
        self.discs = [boss.spawn_telegraph_disc(p, self.radius, self.telegraph_time)
                      for p in self.points]

    def begin_execute(self, boss):
        self._clear_discs()
        player = boss.player
        for point in self.points:
            fx.burst(point + Vec3(0, 0.5, 0), self.strike_tint, count=6, speed=7)
            if player.enabled and horizontal_distance(
                    player.world_position, point) <= self.radius + config.PLAYER_RADIUS:
                player.take_damage(self.damage)
            if self.hazard_factory:
                self.hazard_factory(boss, point)
        fx.play_sound(self.strike_sound)
        if self.on_strike:
            self.on_strike(boss, self.points)

    def cleanup(self, boss):
        self._clear_discs()

    def _clear_discs(self):
        for disc in self.discs:
            destroy(disc)
        self.discs = []


class RadialVolley(AttackPattern):
    """방사형 탄막: 웨이브 × 전방향 탄. 탄 수는 탄막 밀도 배율을 따른다."""

    def __init__(self, name, bullets, damage, speed, recovery,
                 waves=1, wave_delay=0.3, bullet_radius=None, spin=0.0,
                 freeze=None, late_only=False, fire_sound='boss_barrage'):
        self.name = name
        self.bullets = bullets
        self.damage = damage
        self.speed = speed
        self.recovery = recovery
        self.waves = waves
        self.wave_delay = wave_delay
        self.bullet_radius = bullet_radius
        self.spin = spin
        self.freeze = freeze  # (정지 시작, 정지 시간) — 시계탑 후반 패턴
        self.late_only = late_only
        self.fire_sound = fire_sound  # 웨이브 발사음 (보스별 탄막 소리)
        self.disc = None

    def begin_telegraph(self, boss):
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.2)

    def begin_execute(self, boss):
        self._clear(boss)
        self._wave = 0
        self._timer = 0.0
        if self.freeze:  # 탄막 정지 → 일제 재가속 신호음
            fx.play_sound('reaccel')
        self._fire_wave(boss)

    def update_execute(self, boss, dt):
        if self._wave >= self.waves:
            return True
        self._timer -= dt
        if self._timer <= 0:
            self._fire_wave(boss)
        return self._wave >= self.waves

    def _fire_wave(self, boss):
        count = max(1, round(self.bullets * boss.density_mult))
        base_yaw = self._wave * self.spin + random.uniform(0, 360 / count)
        mods = {}
        if self.bullet_radius is not None:
            mods['radius'] = self.bullet_radius
        if self.freeze:
            mods['freeze_after'], mods['freeze_duration'] = self.freeze
        for i in range(count):
            direction = yaw_direction(base_yaw + 360 * i / count)
            boss.fire_bullet(boss.muzzle_position, direction, self.damage,
                             speed=self.speed, **mods)
        fx.play_sound(self.fire_sound)
        self._wave += 1
        self._timer = self.wave_delay

    def cleanup(self, boss):
        self._clear(boss)

    def _clear(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class AimedBurst(AttackPattern):
    """플레이어 조준 공격: 부채꼴 일제 발사(fan) 또는 간격 연사."""

    def __init__(self, name, bullets, damage, speed, recovery,
                 interval=0.1, spread=0.0, fan=False, bullet_radius=None,
                 homing_turn=0.0, hit_effect=None, late_only=False,
                 fire_sound='boss_shot'):
        self.name = name
        self.bullets = bullets
        self.damage = damage
        self.speed = speed
        self.recovery = recovery
        self.interval = interval
        self.spread = spread
        self.fan = fan
        self.bullet_radius = bullet_radius
        self.homing_turn = homing_turn
        self.hit_effect = hit_effect  # callable(target) — 속박 등
        self.late_only = late_only
        self.fire_sound = fire_sound  # 발사음 (보스별 1회 재생)
        self.disc = None

    def begin_telegraph(self, boss):
        boss.face_player()
        self.disc = boss.spawn_telegraph_disc(
            boss.ground_position, boss.hit_radius + 1.2)

    def begin_execute(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None
        if self.fire_sound:  # 발사 시작음 1회 (탄당 X — 부채꼴/연사 공통)
            fx.play_sound(self.fire_sound)
        self._count = max(1, round(self.bullets * boss.density_mult))
        self._fired = 0
        self._timer = 0.0
        if self.fan:
            base = self.spread / 2
            aim = boss.aim_at_player()
            for i in range(self._count):
                offset = -base + self.spread * i / max(1, self._count - 1)
                self._fire(boss, rotate_y(aim, offset))
            self._fired = self._count

    def update_execute(self, boss, dt):
        if self._fired >= self._count:
            return True
        self._timer -= dt
        if self._timer <= 0:
            jitter = random.uniform(-self.spread / 2, self.spread / 2)
            self._fire(boss, rotate_y(boss.aim_at_player(), jitter))
            self._fired += 1
            self._timer = self.interval
        return self._fired >= self._count

    def _fire(self, boss, direction):
        mods = {}
        if self.bullet_radius is not None:
            mods['radius'] = self.bullet_radius
        if self.homing_turn > 0:
            mods['homing_target'] = boss.player
            mods['turn_rate'] = self.homing_turn
        if self.hit_effect:
            mods['hit_effect'] = self.hit_effect
        boss.fire_bullet(boss.muzzle_position, direction, self.damage,
                         speed=self.speed, **mods)

    def cleanup(self, boss):
        if self.disc:
            destroy(self.disc)
            self.disc = None


class ChargeAttack(AttackPattern):
    """직선 돌진: 경로 예고 → 고속 이동, 경로 접촉 1회 피해.

    repeats>1이면 짧은 재조준 예고와 함께 연속 돌진하고,
    trail_factory가 있으면 경로에 장판을 남긴다 (화염 기사 후반).
    """

    def __init__(self, name, damage, speed, charge_range, width, recovery,
                 repeats=1, trail_factory=None, trail_spacing=2.5, late_only=False):
        self.name = name
        self.damage = damage
        self.speed = speed
        self.charge_range = charge_range
        self.width = width
        self.recovery = recovery
        self.repeats = repeats
        self.trail_factory = trail_factory  # callable(boss, point)
        self.trail_spacing = trail_spacing
        self.late_only = late_only
        self.line = None

    def begin_telegraph(self, boss):
        self._aim(boss, self.telegraph_time)

    def _aim(self, boss, duration):
        self._clear_line()
        boss.face_player()
        self.yaw = yaw_to(boss.ground_position, boss.player.world_position)
        self.line = TelegraphLine(boss.ground_position, self.yaw,
                                  self.charge_range, self.width, duration)

    def begin_execute(self, boss):
        self._clear_line()
        self._state = 'charging'
        self._traveled = 0.0
        self._hit_done = False
        self._trail_gap = 0.0
        self._done_repeats = 0
        fx.play_sound('charge')

    def update_execute(self, boss, dt):
        if self._state == 'aim':
            self._aim_timer -= dt
            if self.line:
                if self._aim_timer > config.BOSS_AIM_LOCK_TIME:
                    self.yaw = yaw_to(boss.ground_position, boss.player.world_position)
                    self.line.aim(self.yaw)
                else:  # 돌진 직전 조준 고정
                    self.line.lock()
            if self._aim_timer <= 0:
                self._clear_line()
                self._state = 'charging'
                self._traveled = 0.0
                self._hit_done = False
                self._trail_gap = 0.0
                fx.play_sound('charge')
            return False

        # 돌진 이동
        speed = self.speed * boss.speed_mult
        if boss.weakened:
            speed *= config.BOSS_WEAKEN_SPEED_MULT
        step = min(speed * dt, self.charge_range - self._traveled)
        direction = yaw_direction(self.yaw)
        before = Vec3(boss.position)
        boss.position += direction * step
        boss.position = boss.arena.clamp_inside(boss.position, boss.hit_radius)
        moved = horizontal_distance(boss.position, before)
        self._traveled += step

        # 경로 접촉 피해 (돌진당 1회)
        player = boss.player
        if (not self._hit_done and player.enabled
                and horizontal_distance(player.world_position, boss.world_position)
                <= self.width / 2 + config.PLAYER_RADIUS):
            player.take_damage(self.damage)
            self._hit_done = True

        # 후반: 경로에 화염 장판
        if self.trail_factory:
            self._trail_gap -= moved
            if self._trail_gap <= 0:
                self.trail_factory(boss, boss.ground_position)
                self._trail_gap = self.trail_spacing

        if self._traveled >= self.charge_range - 0.01 or moved < step * 0.3:
            self._done_repeats += 1
            if self._done_repeats >= self._active_repeats(boss):
                return True
            self._state = 'aim'
            self._aim_timer = config.FLAME_RECHARGE_TELEGRAPH
            self._aim(boss, config.FLAME_RECHARGE_TELEGRAPH)
        return False

    def _active_repeats(self, boss):
        return self.repeats

    def cleanup(self, boss):
        self._clear_line()

    def _clear_line(self):
        if self.line:
            destroy(self.line)
            self.line = None


class ArcSlam(AttackPattern):
    """도약 후 내려찍기: 착지 지점 장판 경고 → 포물선 낙하 → 광역 피해."""

    def __init__(self, name, damage, radius, airtime, height, recovery,
                 late_only=False):
        self.name = name
        self.damage = damage
        self.radius = radius
        self.airtime = airtime
        self.height = height
        self.recovery = recovery
        self.late_only = late_only
        self.disc = None

    def begin_telegraph(self, boss):
        aim = boss.arena.clamp_inside(Vec3(boss.player.world_position), boss.hit_radius)
        self.target = Vec3(aim.x, 0, aim.z)
        self.disc = boss.spawn_telegraph_disc(self.target, self.radius)

    def begin_execute(self, boss):
        self.start = Vec3(boss.position)
        self.end = Vec3(self.target.x, boss.position.y, self.target.z)
        self.duration = self.airtime / boss.speed_mult
        self.elapsed = 0.0

    def update_execute(self, boss, dt):
        self.elapsed += dt
        k = min(1.0, self.elapsed / self.duration)
        pos = self.start + (self.end - self.start) * k
        pos.y += math.sin(math.pi * k) * self.height
        boss.position = pos
        if k < 1.0:
            return False
        self._clear()
        fx.burst(self.target + Vec3(0, 0.5, 0), color.orange, count=10, speed=9)
        fx.play_sound('slam')
        player = boss.player
        if player.enabled and horizontal_distance(
                player.world_position, self.target) <= self.radius + config.PLAYER_RADIUS:
            player.take_damage(self.damage)
        return True

    def cleanup(self, boss):
        self._clear()

    def _clear(self):
        if self.disc:
            destroy(self.disc)
            self.disc = None
