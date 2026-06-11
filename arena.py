"""아레나: 바닥 + 경계 벽 + 탈출 장치/탈출구 + 랜덤 장애물.

- 모양 변형: 'square'(기본 사각) / 'circle'(원형 — 리바이어던·시계탑 수호자).
  원형은 벽 세그먼트 링으로 표현하고, 경계 판정은 반지름 기반으로 처리한다.
- 얕은 물(water): 리바이어던 전용 비주얼 (게임플레이 영향 없음).
- 충돌: 벽/바닥/장애물에 box collider(카메라 보정·조준 레이캐스트용),
  탄환·이동은 물리 엔진 없이 blocks_sphere()/clamp_inside()로 처리.
- 장애물: 스테이지 진입 시 4~8개 랜덤 기둥. 탈출 장치 위치는 고정.
"""

import math
import random

from ursina import Entity, Vec3, color, destroy

import config

GATE_DIRECTIONS = {
    'north': Vec3(0, 0, 1),
    'south': Vec3(0, 0, -1),
    'east': Vec3(1, 0, 0),
    'west': Vec3(-1, 0, 0),
}

_CIRCLE_WALL_SEGMENTS = 16


class Arena(Entity):
    def __init__(self, shape='square', water=False, **kwargs):
        super().__init__(**kwargs)
        size = config.ARENA_SIZE
        wall_t = config.ARENA_WALL_THICKNESS
        # 내부 반치수: 사각형은 벽 안쪽 면까지, 원형은 반지름으로 사용
        self.inner_half = size / 2 - wall_t / 2
        self.shape = shape
        self.water = water

        self.floor = Entity(
            parent=self,
            model='cube',
            scale=(size, 1, size),
            position=(0, -0.5, 0),
            color=color.gray,
            texture='white_cube',
            texture_scale=(size, size),
            collider='box',
        )

        # 탈출 장치 (고정 위치 — 스테이지 10에서는 stage_manager가 비활성화)
        self.escape_device = Entity(parent=self, position=Vec3(*config.ESCAPE_DEVICE_POS))
        Entity(
            parent=self.escape_device, model='cube', color=color.rgb(0.2, 0.5, 0.6),
            scale=(0.9, 1.6, 0.9), position=(0, 0.8, 0),
        )
        Entity(
            parent=self.escape_device, model='sphere', color=color.cyan, unlit=True,
            scale=0.5, position=(0, 1.9, 0),
        )
        self.gate = None
        self.gate_direction = None
        self.walls = []
        self._variant_root = None   # 모양별 벽/물 비주얼
        self.obstacles = []

        self.configure(shape, water)

    # ── 모양 변형 ─────────────────────────────────────────
    def configure(self, shape='square', water=False):
        """아레나 모양을 재구성한다 (스테이지 진입 시 보스에 맞춰 호출)."""
        self.shape = shape
        self.water = water
        self.close_gate()
        self.clear_obstacles()
        if self._variant_root:
            destroy(self._variant_root)
        self._variant_root = Entity(parent=self)
        self.walls = []
        if shape == 'circle':
            self._build_circle_walls()
        else:
            self._build_square_walls()
        if water:
            Entity(
                parent=self._variant_root, model='circle', rotation_x=90,
                position=(0, 0.02, 0), scale=self.inner_half * 2,
                color=color.rgba(0.2, 0.5, 0.9, 0.35), unlit=True,
            )

    def _build_square_walls(self):
        size = config.ARENA_SIZE
        wall_h = config.ARENA_WALL_HEIGHT
        wall_t = config.ARENA_WALL_THICKNESS
        half = size / 2
        wall_color = color.rgb(0.35, 0.37, 0.42)
        wall_specs = [
            ((0, wall_h / 2, half), (size, wall_h, wall_t)),   # 북
            ((0, wall_h / 2, -half), (size, wall_h, wall_t)),  # 남
            ((half, wall_h / 2, 0), (wall_t, wall_h, size)),   # 동
            ((-half, wall_h / 2, 0), (wall_t, wall_h, size)),  # 서
        ]
        self.walls = [
            Entity(
                parent=self._variant_root,
                model='cube',
                position=pos,
                scale=scale,
                color=wall_color,
                texture='white_cube',
                texture_scale=(max(scale[0], scale[2]), scale[1]),
                collider='box',
            )
            for pos, scale in wall_specs
        ]

    def _build_circle_walls(self):
        wall_h = config.ARENA_WALL_HEIGHT
        wall_t = config.ARENA_WALL_THICKNESS
        ring_radius = self.inner_half + wall_t / 2
        segment_length = 2 * math.pi * ring_radius / _CIRCLE_WALL_SEGMENTS * 1.12
        wall_color = color.rgb(0.32, 0.36, 0.44)
        for i in range(_CIRCLE_WALL_SEGMENTS):
            angle = 2 * math.pi * i / _CIRCLE_WALL_SEGMENTS
            tangent = Vec3(-math.sin(angle), 0, math.cos(angle))
            self.walls.append(Entity(
                parent=self._variant_root,
                model='cube',
                position=(math.cos(angle) * ring_radius, wall_h / 2,
                          math.sin(angle) * ring_radius),
                rotation_y=math.degrees(math.atan2(tangent.x, tangent.z)),
                scale=(segment_length, wall_h, wall_t),
                color=wall_color,
                collider='box',
            ))

    # ── 장애물 ────────────────────────────────────────────
    def clear_obstacles(self):
        for obstacle in self.obstacles:
            destroy(obstacle)
        self.obstacles = []

    def spawn_obstacles(self, keep_clear=(), count=None):
        """기둥 장애물을 랜덤 배치한다. keep_clear 좌표 주변은 비워 둔다."""
        self.clear_obstacles()
        if count is None:
            count = random.randint(config.OBSTACLE_MIN_COUNT, config.OBSTACLE_MAX_COUNT)
        bound = self.inner_half - config.OBSTACLE_EDGE_MARGIN
        attempts = 0
        while len(self.obstacles) < count and attempts < count * 30:
            attempts += 1
            if self.shape == 'circle':
                angle = random.uniform(0, 2 * math.pi)
                dist = math.sqrt(random.random()) * bound
                pos = Vec3(math.cos(angle) * dist, 0, math.sin(angle) * dist)
            else:
                pos = Vec3(random.uniform(-bound, bound), 0, random.uniform(-bound, bound))
            radius = random.uniform(*config.OBSTACLE_RADIUS_RANGE)
            if any(self._horizontal_distance(pos, Vec3(*p)) <
                   config.OBSTACLE_CLEAR_MARGIN for p in keep_clear):
                continue
            if any(self._horizontal_distance(pos, o.position) <
                   radius + o.obstacle_radius + 1.0 for o in self.obstacles):
                continue
            height = random.uniform(*config.OBSTACLE_HEIGHT_RANGE)
            obstacle = Entity(
                parent=self,
                model='cube',
                position=(pos.x, height / 2, pos.z),
                scale=(radius * 2, height, radius * 2),
                color=color.rgb(0.28, 0.3, 0.36),
                texture='white_cube',
                collider='box',
            )
            obstacle.obstacle_radius = radius
            obstacle.obstacle_height = height
            self.obstacles.append(obstacle)

    @staticmethod
    def _horizontal_distance(a, b):
        return math.sqrt((a.x - b.x) ** 2 + (a.z - b.z) ** 2)

    # ── 충돌 / 이동 경계 ──────────────────────────────────
    def blocks_sphere(self, position, radius):
        """반경 radius인 구가 벽/바닥/장애물에 닿았는지 검사한다."""
        if position.y - radius <= 0:
            return True
        limit = self.inner_half - radius
        if self.shape == 'circle':
            if position.x ** 2 + position.z ** 2 >= limit * limit:
                return True
        elif abs(position.x) >= limit or abs(position.z) >= limit:
            return True
        for obstacle in self.obstacles:
            if position.y - radius < obstacle.obstacle_height:
                reach = obstacle.obstacle_radius + radius
                dx = position.x - obstacle.x
                dz = position.z - obstacle.z
                if dx * dx + dz * dz < reach * reach:
                    return True
        return False

    def clamp_inside(self, position, radius):
        """위치를 아레나 내부로 클램프하고 장애물 밖으로 밀어낸다."""
        limit = self.inner_half - radius
        if self.shape == 'circle':
            dist = math.sqrt(position.x ** 2 + position.z ** 2)
            if dist > limit and dist > 0:
                scale = limit / dist
                position.x *= scale
                position.z *= scale
        else:
            position.x = max(-limit, min(limit, position.x))
            position.z = max(-limit, min(limit, position.z))
        for obstacle in self.obstacles:
            reach = obstacle.obstacle_radius + radius
            dx = position.x - obstacle.x
            dz = position.z - obstacle.z
            dist_sq = dx * dx + dz * dz
            if dist_sq < reach * reach:
                dist = math.sqrt(dist_sq)
                if dist < 0.001:
                    dx, dist = 1.0, 1.0
                position.x = obstacle.x + dx / dist * reach
                position.z = obstacle.z + dz / dist * reach
        return position

    # ── 탈출 장치 / 탈출구 ────────────────────────────────
    @property
    def device_position(self):
        return self.escape_device.world_position

    def set_device_active(self, active):
        self.escape_device.enabled = active

    def gate_position(self, direction):
        """탈출구(벽 안쪽 면 중앙)의 바닥 기준 월드 좌표."""
        unit = GATE_DIRECTIONS[direction]
        return Vec3(unit.x * self.inner_half, 0, unit.z * self.inner_half)

    def open_gate(self, direction):
        """4방향 벽 중 한 곳에 탈출구 표시를 연다."""
        self.close_gate()
        self.gate_direction = direction
        unit = GATE_DIRECTIONS[direction]
        pos = self.gate_position(direction)
        width, height = config.ESCAPE_GATE_SIZE
        self.gate = Entity(
            parent=self,
            model='quad',
            double_sided=True,
            unlit=True,
            color=color.rgba(0.2, 1.0, 0.5, 0.65),
            scale=(width, height),
            position=Vec3(pos.x - unit.x * 0.15, height / 2, pos.z - unit.z * 0.15),
            rotation_y=0 if direction in ('north', 'south') else 90,
        )

    def close_gate(self):
        if self.gate:
            destroy(self.gate)
        self.gate = None
        self.gate_direction = None
