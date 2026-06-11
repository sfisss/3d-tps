"""사각 아레나: 평평한 바닥 + 4면 벽 + 탈출 장치/탈출구.

벽/바닥에는 box collider를 달아 카메라 보정·조준점 레이캐스트에 사용하고,
탄환 충돌은 물리 엔진 없이 blocks_sphere()의 경계 검사로 처리한다.
탈출 장치는 아레나당 1개 고정 위치, 탈출구는 4면 벽 중 한 곳에 열린다.
"""

from ursina import Entity, Vec3, color, destroy

import config

GATE_DIRECTIONS = {
    'north': Vec3(0, 0, 1),
    'south': Vec3(0, 0, -1),
    'east': Vec3(1, 0, 0),
    'west': Vec3(-1, 0, 0),
}


class Arena(Entity):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        size = config.ARENA_SIZE
        wall_h = config.ARENA_WALL_HEIGHT
        wall_t = config.ARENA_WALL_THICKNESS
        half = size / 2

        # 탄환·플레이어가 머물 수 있는 내부 반치수 (벽 안쪽 면까지)
        self.inner_half = half - wall_t / 2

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

        wall_color = color.rgb(0.35, 0.37, 0.42)
        wall_specs = [
            ((0, wall_h / 2, half), (size, wall_h, wall_t)),   # 북
            ((0, wall_h / 2, -half), (size, wall_h, wall_t)),  # 남
            ((half, wall_h / 2, 0), (wall_t, wall_h, size)),   # 동
            ((-half, wall_h / 2, 0), (wall_t, wall_h, size)),  # 서
        ]
        self.walls = [
            Entity(
                parent=self,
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

    def blocks_sphere(self, position, radius):
        """반경 radius인 구가 벽 또는 바닥에 닿았는지 검사한다."""
        if position.y - radius <= 0:
            return True
        limit = self.inner_half - radius
        return abs(position.x) >= limit or abs(position.z) >= limit

    def clamp_inside(self, position, radius):
        """위치를 아레나 내부로 클램프해 반환한다 (플레이어 이동용)."""
        limit = self.inner_half - radius
        position.x = max(-limit, min(limit, position.x))
        position.z = max(-limit, min(limit, position.z))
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
        """4면 벽 중 한 곳에 탈출구 표시를 연다."""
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
