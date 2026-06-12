"""탄환 오브젝트 풀 (크기 500). 플레이어 탄과 보스 탄이 같은 풀을 공유한다.

- 탄은 기본 직선 비행, 충돌은 물리 엔진 없이 구(sphere) 거리 검사
- 벽/바닥/장애물 충돌 또는 최대 사거리 도달 시 풀로 반환
- 진영(faction): 'player' 탄은 보스를, 'enemy' 탄은 플레이어를 맞힌다.
- 확장 모드 (보스 패턴용):
  · homing_target/turn_rate — 유도탄 (크리스탈 고르곤, 역병 의사).
    유도는 발사 후 HOMING_DURATION 동안만 유지되고 이후 직진한다.
  · hit_effect(target)      — 명중 시 추가 효과 (거미줄 속박 등)
  · split_count             — 사거리 만료 시 분열 (수정탄 분열)
  · freeze_after/duration   — 발사 후 정지 → 일제 재가속 (시계탑 수호자)
  · pool.time_zones         — 시간 가속/감속 구역: 구역 내 탄속 변화
- 피격 대상 인터페이스: register_target(entity, hit_by=진영). 대상은
  `hit_radius`와 `take_damage(amount)`를 가져야 하며, 피격 중심이 원점과
  다르면 `hit_center_world`, 일시적 무적(잠수 등)은 `hittable=False`로 표현.
"""

import math

from ursina import Entity, Vec3, color, time

import config

FACTION_COLORS = {
    'player': color.yellow,
    'enemy': color.rgb(1.0, 0.3, 0.25),
}


class Bullet(Entity):
    def __init__(self, pool, **kwargs):
        super().__init__(
            model='sphere',
            color=color.yellow,
            unlit=True,                      # 라이팅/그림자 비활성
            scale=config.BULLET_RADIUS * 2,
            enabled=False,
            **kwargs,
        )
        self.pool = pool
        self.direction = Vec3(0, 0, 1)
        self.speed = config.BULLET_SPEED
        self.damage = config.PLAYER_DAMAGE
        self.traveled = 0.0
        self.age = 0.0
        self.radius = config.BULLET_RADIUS
        self.faction = 'player'
        self.pierce = False        # 관통탄: 벽·대상을 관통, 사거리로만 소멸
        self.hit_targets = set()   # 관통 시 대상당 1회만 타격
        self.homing_target = None
        self.turn_rate = 0.0       # 유도 선회 속도 (도/s)
        self.hit_effect = None     # callable(target) — 명중 시 추가 효과
        self.split_count = 0       # 사거리 만료 시 분열 수
        self.split_damage = 0.0
        self.freeze_after = 0.0
        self.freeze_duration = 0.0

    def fire(self, position, direction, damage, faction='player',
             speed=None, radius=None, pierce=False,
             homing_target=None, turn_rate=0.0, hit_effect=None,
             split_count=0, split_damage=None,
             freeze_after=0.0, freeze_duration=0.0):
        self.world_position = position
        self.direction = direction.normalized()
        self.damage = damage
        self.faction = faction
        self.speed = speed if speed is not None else config.BULLET_SPEED
        self.radius = radius if radius is not None else config.BULLET_RADIUS
        self.scale = self.radius * 2
        self.color = FACTION_COLORS[faction]
        self.traveled = 0.0
        self.age = 0.0
        self.pierce = pierce
        self.hit_targets.clear()
        self.homing_target = homing_target
        self.turn_rate = turn_rate
        self.hit_effect = hit_effect
        self.split_count = split_count
        self.split_damage = split_damage if split_damage is not None else damage
        self.freeze_after = freeze_after
        self.freeze_duration = freeze_duration
        self.enabled = True

    def update(self):
        dt = time.dt
        self.age += dt
        frozen = (self.freeze_after > 0
                  and self.freeze_after <= self.age < self.freeze_after + self.freeze_duration)
        if not frozen:
            # 유도는 HOMING_DURATION 동안만 — 이후 직진해 벽 뒤로 회피 가능
            if (self.homing_target and self.homing_target.enabled
                    and self.turn_rate > 0 and self.age <= config.HOMING_DURATION):
                self._steer(dt)
            step = self.speed * dt * self._zone_factor()
            self.position += self.direction * step
            self.traveled += step

        if self.traveled >= config.BULLET_MAX_RANGE:
            self._split()
            self.despawn()
            return
        if not self.pierce and self.pool.arena.blocks_sphere(self.position, self.radius):
            self.despawn()
            return

        # 등록된 대상(보스/플레이어/소환물)과 구 거리 검사
        for target in self.pool.targets[self.faction]:
            if not target.enabled or not getattr(target, 'hittable', True):
                continue
            if target in self.hit_targets:
                continue
            center = getattr(target, 'hit_center_world', target.world_position)
            reach = self.radius + target.hit_radius
            if (self.world_position - center).length_squared() <= reach * reach:
                self.on_hit(target)
                if not self.enabled:
                    return

    def _steer(self, dt):
        """유도: 목표 방향으로 초당 turn_rate도까지 선회한다."""
        center = getattr(self.homing_target, 'hit_center_world',
                         self.homing_target.world_position)
        desired = center - self.world_position
        if desired.length() < 0.001:
            return
        desired = desired.normalized()
        current_yaw = math.atan2(self.direction.x, self.direction.z)
        desired_yaw = math.atan2(desired.x, desired.z)
        diff = (desired_yaw - current_yaw + math.pi) % (2 * math.pi) - math.pi
        max_turn = math.radians(self.turn_rate) * dt
        new_yaw = current_yaw + max(-max_turn, min(max_turn, diff))
        horizontal = math.sqrt(self.direction.x ** 2 + self.direction.z ** 2)
        self.direction = Vec3(
            math.sin(new_yaw) * horizontal, desired.y * 0.5 + self.direction.y * 0.5,
            math.cos(new_yaw) * horizontal,
        ).normalized()

    def _zone_factor(self):
        """시간 가속/감속 구역의 탄속 배율 (구역 밖 1.0)."""
        factor = 1.0
        for zone in self.pool.time_zones:
            offset = self.world_position - zone.world_position
            offset.y = 0
            if offset.length() <= zone.radius:
                factor *= zone.factor
        return factor

    def _split(self):
        """사거리 만료 시 분열 (수정탄 등). 분열탄은 재분열하지 않는다."""
        if self.split_count <= 0:
            return
        base_yaw = math.atan2(self.direction.x, self.direction.z)
        for i in range(self.split_count):
            yaw = base_yaw + 2 * math.pi * i / self.split_count
            direction = Vec3(math.sin(yaw), 0, math.cos(yaw))
            self.pool.spawn(self.world_position, direction, self.split_damage,
                            faction=self.faction, speed=self.speed,
                            radius=self.radius * 0.7)

    def on_hit(self, target):
        """맞은 대상에게 대미지를 전달한다. 관통탄은 계속 비행, 일반탄은 풀로 반환."""
        target.take_damage(self.damage)
        if self.hit_effect:
            self.hit_effect(target)
        if self.pierce:
            self.hit_targets.add(target)
        else:
            self.despawn()

    def despawn(self):
        if self.enabled:
            self.enabled = False
            self.homing_target = None
            self.hit_effect = None
            self.pool.release(self)


class BulletPool:
    def __init__(self, arena, size=config.BULLET_POOL_SIZE):
        self.arena = arena
        # 진영별 피격 대상: 'player' 탄에 맞는 대상(보스들) / 'enemy' 탄에 맞는 대상(플레이어)
        self.targets = {'player': [], 'enemy': []}
        self.time_zones = []  # 시간 가속/감속 구역 (radius/factor를 가진 엔티티)
        self.bullets = [Bullet(self) for _ in range(size)]
        self.free = list(self.bullets)
        self.active = []

    def register_target(self, entity, hit_by='player'):
        if entity not in self.targets[hit_by]:
            self.targets[hit_by].append(entity)

    def unregister_target(self, entity):
        for targets in self.targets.values():
            if entity in targets:
                targets.remove(entity)

    def spawn(self, position, direction, damage, faction='player', **mods):
        if self.free:
            bullet = self.free.pop()
        else:
            # 풀 고갈 시 가장 오래된 활성 탄을 재사용
            bullet = self.active.pop(0)
        self.active.append(bullet)
        bullet.fire(position, direction, damage, faction, **mods)
        return bullet

    def release(self, bullet):
        if bullet in self.active:
            self.active.remove(bullet)
        self.free.append(bullet)

    def clear_active(self):
        """활성 탄을 전부 풀로 반환한다 (스테이지 전환용)."""
        for bullet in list(self.active):
            bullet.despawn()

    @property
    def active_count(self):
        return len(self.active)
