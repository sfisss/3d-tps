"""탄환 오브젝트 풀 (크기 500).

- 탄은 직선 비행, 충돌은 물리 엔진 없이 구(sphere) 거리 검사
- 벽/바닥 충돌 또는 최대 사거리 도달 시 풀로 반환
- 피격 대상 인터페이스: BulletPool.register_target()로 등록된 엔티티는
  `hit_radius` 속성과 `take_damage(amount)` 메서드를 가져야 하며,
  명중 시 Bullet.on_hit(target)이 대미지를 전달한다. (다음 작업의 보스용)
"""

from ursina import Entity, Vec3, color, time

import config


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

    def fire(self, position, direction, damage):
        self.world_position = position
        self.direction = direction.normalized()
        self.damage = damage
        self.traveled = 0.0
        self.enabled = True

    def update(self):
        step = self.speed * time.dt
        self.position += self.direction * step
        self.traveled += step

        if self.traveled >= config.BULLET_MAX_RANGE:
            self.despawn()
            return
        if self.pool.arena.blocks_sphere(self.position, self.radius):
            self.despawn()
            return

        # 등록된 대상(보스 등)과 구 거리 검사
        for target in self.pool.targets:
            if not target.enabled:
                continue
            reach = self.radius + target.hit_radius
            if (self.world_position - target.world_position).length_squared() <= reach * reach:
                self.on_hit(target)
                return

    def on_hit(self, target):
        """맞은 대상에게 대미지를 전달하고 풀로 반환한다."""
        target.take_damage(self.damage)
        self.despawn()

    def despawn(self):
        if self.enabled:
            self.enabled = False
            self.pool.release(self)


class BulletPool:
    def __init__(self, arena, size=config.BULLET_POOL_SIZE):
        self.arena = arena
        self.targets = []  # hit_radius / take_damage()를 가진 피격 대상
        self.bullets = [Bullet(self) for _ in range(size)]
        self.free = list(self.bullets)
        self.active = []

    def register_target(self, entity):
        if entity not in self.targets:
            self.targets.append(entity)

    def unregister_target(self, entity):
        if entity in self.targets:
            self.targets.remove(entity)

    def spawn(self, position, direction, damage):
        if self.free:
            bullet = self.free.pop()
        else:
            # 풀 고갈 시 가장 오래된 활성 탄을 재사용
            bullet = self.active.pop(0)
        self.active.append(bullet)
        bullet.fire(position, direction, damage)
        return bullet

    def release(self, bullet):
        if bullet in self.active:
            self.active.remove(bullet)
        self.free.append(bullet)

    @property
    def active_count(self):
        return len(self.active)
