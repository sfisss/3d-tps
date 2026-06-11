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
        self.hit_radius = config.PLAYER_HEIGHT / 2  # 보스 탄환의 구 거리 판정용

        self._dash_time_left = 0.0
        self._dash_cooldown_left = 0.0
        self._dash_direction = Vec3(0, 0, 1)
        self._slow_mult = 1.0
        self._slow_timer = 0.0

    # ── 이동 ──────────────────────────────────────────────
    def update(self):
        self._dash_cooldown_left = max(0.0, self._dash_cooldown_left - time.dt)
        self._slow_timer = max(0.0, self._slow_timer - time.dt)

        if self._dash_time_left > 0:
            self._dash_time_left -= time.dt
            self.position += self._dash_direction * config.DASH_SPEED * time.dt
        else:
            direction = self._move_direction()
            if direction.length() > 0:
                self.position += direction * self.move_speed * time.dt

        self.position = self.arena.clamp_inside(self.position, config.PLAYER_RADIUS)

    @property
    def move_speed(self):
        """기본 이동 속도 × 슬로우 배율 (점액 장판 등). 대시 속도는 영향 없음."""
        if self._slow_timer > 0:
            return config.PLAYER_MOVE_SPEED * self._slow_mult
        return config.PLAYER_MOVE_SPEED

    def apply_slow(self, mult, duration):
        """이동 속도 배율 디버프. 장판 위에 있는 동안 매 프레임 갱신된다."""
        self._slow_mult = mult
        self._slow_timer = max(self._slow_timer, duration)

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
        if self.hp <= 0:
            return
        self.hp = max(0, self.hp - amount)

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)

    @property
    def is_dead(self):
        return self.hp <= 0

    def reset(self, position):
        """스테이지 시작/리스폰: 위치·HP·대시·슬로우 초기화."""
        self.position = position
        self.hp = self.max_hp
        self._dash_time_left = 0.0
        self._dash_cooldown_left = 0.0
        self._slow_timer = 0.0
        self._slow_mult = 1.0
        self.enabled = True

    @property
    def hit_center_world(self):
        """보스 탄환의 구 거리 판정 중심 (원점은 발이라 몸 중앙으로 보정)."""
        return self.world_position + Vec3(0, config.PLAYER_HEIGHT / 2, 0)

    @property
    def muzzle_world_position(self):
        return (
            self.world_position
            + Vec3(0, config.MUZZLE_HEIGHT, 0)
            + self.right * config.MUZZLE_SIDE
            + self.forward * config.MUZZLE_FORWARD
        )
