"""3인칭 카메라 리그.

- 기본 오른쪽 어깨 뒤 고정, V키로 좌/우 어깨 전환
- 마우스로 yaw/pitch 회전, 플레이어 yaw를 카메라에 동기화
- 우클릭 홀드 시 FOV 60 → 40 줌
- 피벗→카메라 레이캐스트로 벽 파묻힘 보정
"""

from ursina import Entity, Vec3, camera, mouse, held_keys, time, raycast, lerp

import config


class CameraRig(Entity):
    def __init__(self, player, **kwargs):
        super().__init__(**kwargs)
        self.player = player
        self.yaw = player.rotation_y
        self.pitch = 12
        self.shoulder_side = 1  # 1=오른쪽, -1=왼쪽
        self.sensitivity = config.MOUSE_SENSITIVITY  # 일시정지 메뉴에서 조절
        self._shoulder_x = config.CAMERA_SHOULDER_OFFSET

        camera.parent = self
        camera.position = Vec3(self._shoulder_x, 0, -config.CAMERA_DISTANCE)
        camera.rotation = (0, 0, 0)
        camera.fov = config.CAMERA_FOV

    def input(self, key):
        if key == 'v':
            self.shoulder_side *= -1

    def update(self):
        # 마우스 에임
        self.yaw += mouse.velocity[0] * self.sensitivity
        self.pitch -= mouse.velocity[1] * self.sensitivity
        self.pitch = max(config.CAMERA_PITCH_MIN, min(config.CAMERA_PITCH_MAX, self.pitch))

        self.position = self.player.world_position + Vec3(0, config.CAMERA_PIVOT_HEIGHT, 0)
        self.rotation = (self.pitch, self.yaw, 0)
        self.player.rotation_y = self.yaw

        # 어깨 전환 보간
        target_x = self.shoulder_side * config.CAMERA_SHOULDER_OFFSET
        self._shoulder_x = lerp(
            self._shoulder_x, target_x, time.dt * config.CAMERA_SHOULDER_LERP_SPEED
        )

        # 벽 충돌 보정: 피벗에서 목표 카메라 위치로 레이캐스트
        desired_world = (
            self.world_position
            + self.right * self._shoulder_x
            - self.forward * config.CAMERA_DISTANCE
        )
        offset = desired_world - self.world_position
        distance = offset.length()
        direction = offset / distance
        hit = raycast(self.world_position, direction, distance=distance, ignore=(self, self.player))
        if hit.hit:
            distance = max(config.CAMERA_MIN_DISTANCE, hit.distance - config.CAMERA_WALL_MARGIN)
        camera.world_position = self.world_position + direction * distance

        # 줌
        target_fov = config.CAMERA_ZOOM_FOV if held_keys['right mouse'] else config.CAMERA_FOV
        camera.fov = lerp(camera.fov, target_fov, time.dt * config.CAMERA_ZOOM_LERP_SPEED)

    def aim_point(self):
        """크로스헤어(화면 중앙)가 가리키는 월드 좌표를 반환한다."""
        origin = camera.world_position
        direction = camera.forward
        hit = raycast(
            origin, direction,
            distance=config.AIM_RAY_DISTANCE,
            ignore=(self, self.player),
        )
        if hit.hit:
            return hit.world_point
        return origin + direction * config.AIM_RAY_DISTANCE
