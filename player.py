"""플레이어: WASD 이동(카메라 기준), HP, 대시(Left Shift)."""

from ursina import Entity, Vec3, color, held_keys, time

import config


class Player(Entity):
    """position은 발 위치(y=0이 바닥). 회전은 카메라 리그가 yaw만 동기화한다."""

    def __init__(self, arena, **kwargs):
        super().__init__(**kwargs)
        self.arena = arena

        self.body = Entity(
            parent=self,
            model='cube',
            color=color.azure,
            scale=(0.8, config.PLAYER_HEIGHT * 0.75, 0.6),
            position=(0, config.PLAYER_HEIGHT * 0.75 / 2, 0),
        )
        self.head = Entity(
            parent=self,
            model='cube',
            color=color.cyan,
            scale=(0.5, 0.4, 0.5),
            position=(0, config.PLAYER_HEIGHT * 0.75 + 0.25, 0),
        )
        self.gun = Entity(
            parent=self,
            model='cube',
            color=color.dark_gray,
            scale=(0.15, 0.15, 0.9),
            position=(config.MUZZLE_SIDE, config.MUZZLE_HEIGHT, 0.4),
        )

        self.max_hp = config.PLAYER_MAX_HP
        self.hp = self.max_hp

        self._dash_time_left = 0.0
        self._dash_cooldown_left = 0.0
        self._dash_direction = Vec3(0, 0, 1)

    # ── 이동 ──────────────────────────────────────────────
    def update(self):
        self._dash_cooldown_left = max(0.0, self._dash_cooldown_left - time.dt)

        if self._dash_time_left > 0:
            self._dash_time_left -= time.dt
            self.position += self._dash_direction * config.DASH_SPEED * time.dt
        else:
            direction = self._move_direction()
            if direction.length() > 0:
                self.position += direction * config.PLAYER_MOVE_SPEED * time.dt

        self.position = self.arena.clamp_inside(self.position, config.PLAYER_RADIUS)

    def _move_direction(self):
        """WASD 입력을 캐릭터(=카메라) yaw 기준 수평 방향으로 변환."""
        x = held_keys['d'] - held_keys['a']
        z = held_keys['w'] - held_keys['s']
        direction = self.forward * z + self.right * x
        direction.y = 0
        if direction.length() > 0:
            direction = direction.normalized()
        return direction

    # ── 대시 ──────────────────────────────────────────────
    def input(self, key):
        if key == 'left shift':
            self.try_dash()

    def try_dash(self):
        if self._dash_cooldown_left > 0:
            return
        direction = self._move_direction()
        if direction.length() == 0:
            direction = Vec3(self.forward.x, 0, self.forward.z).normalized()
        self._dash_direction = direction
        self._dash_time_left = config.DASH_DURATION
        self._dash_cooldown_left = config.DASH_COOLDOWN

    @property
    def is_dashing(self):
        return self._dash_time_left > 0

    @property
    def dash_cooldown_ratio(self):
        """0=방금 사용, 1=사용 가능. HUD 인디케이터용."""
        return 1.0 - self._dash_cooldown_left / config.DASH_COOLDOWN

    # ── HP ───────────────────────────────────────────────
    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)

    @property
    def muzzle_world_position(self):
        return (
            self.world_position
            + Vec3(0, config.MUZZLE_HEIGHT, 0)
            + self.right * config.MUZZLE_SIDE
            + self.forward * config.MUZZLE_FORWARD
        )
