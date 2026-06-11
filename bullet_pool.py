"""탄환 오브젝트 풀 (크기 500). 플레이어 탄과 보스 탄이 같은 풀을 공유한다.

- 탄은 직선 비행, 충돌은 물리 엔진 없이 구(sphere) 거리 검사
- 벽/바닥 충돌 또는 최대 사거리 도달 시 풀로 반환
- 진영(faction): 'player' 탄은 보스를, 'enemy' 탄은 플레이어를 맞힌다.
- 피격 대상 인터페이스: BulletPool.register_target(entity, hit_by=진영)으로
  등록된 엔티티는 `hit_radius` 속성과 `take_damage(amount)` 메서드를 가져야
  하며, 명중 시 Bullet.on_hit(target)이 대미지를 전달한다.
  피격 중심이 원점과 다르면 `hit_center_world` 속성을 추가로 제공한다.
"""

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
        self.radius = config.BULLET_RADIUS
        self.faction = 'player'
        self.pierce = False        # 관통탄: 벽·대상을 관통, 사거리로만 소멸
        self.hit_targets = set()   # 관통 시 대상당 1회만 타격

    def fire(self, position, direction, damage, faction='player',
             speed=None, radius=None, pierce=False):
        self.world_position = position
        self.direction = direction.normalized()
        self.damage = damage
        self.faction = faction
        self.speed = speed if speed is not None else config.BULLET_SPEED
        self.radius = radius if radius is not None else config.BULLET_RADIUS
        self.scale = self.radius * 2
        self.color = FACTION_COLORS[faction]
        self.traveled = 0.0
        self.pierce = pierce
        self.hit_targets.clear()
        self.enabled = True

    def update(self):
        step = self.speed * time.dt
        self.position += self.direction * step
        self.traveled += step

        if self.traveled >= config.BULLET_MAX_RANGE:
            self.despawn()
            return
        if not self.pierce and self.pool.arena.blocks_sphere(self.position, self.radius):
            self.despawn()
            return

        # 등록된 대상(보스/플레이어)과 구 거리 검사
        for target in self.pool.targets[self.faction]:
            if not target.enabled or target in self.hit_targets:
                continue
            center = getattr(target, 'hit_center_world', target.world_position)
            reach = self.radius + target.hit_radius
            if (self.world_position - center).length_squared() <= reach * reach:
                self.on_hit(target)
                if not self.enabled:
                    return

    def on_hit(self, target):
        """맞은 대상에게 대미지를 전달한다. 관통탄은 계속 비행, 일반탄은 풀로 반환."""
        target.take_damage(self.damage)
        if self.pierce:
            self.hit_targets.add(target)
        else:
            self.despawn()

    def despawn(self):
        if self.enabled:
            self.enabled = False
            self.pool.release(self)


class BulletPool:
    def __init__(self, arena, size=config.BULLET_POOL_SIZE):
        self.arena = arena
        # 진영별 피격 대상: 'player' 탄에 맞는 대상(보스들) / 'enemy' 탄에 맞는 대상(플레이어)
        self.targets = {'player': [], 'enemy': []}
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

    def spawn(self, position, direction, damage, faction='player',
              speed=None, radius=None, pierce=False):
        if self.free:
            bullet = self.free.pop()
        else:
            # 풀 고갈 시 가장 오래된 활성 탄을 재사용
            bullet = self.active.pop(0)
        self.active.append(bullet)
        bullet.fire(position, direction, damage, faction, speed, radius, pierce)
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
