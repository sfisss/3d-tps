"""테스트용 사각 아레나: 평평한 바닥 + 4면 벽.

벽/바닥에는 box collider를 달아 카메라 보정·조준점 레이캐스트에 사용하고,
탄환 충돌은 물리 엔진 없이 blocks_sphere()의 경계 검사로 처리한다.
"""

from ursina import Entity, color

import config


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
