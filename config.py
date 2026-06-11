"""게임 밸런스/설정 상수. 모든 수치는 여기서만 정의한다."""

# ── 플레이어 ──────────────────────────────────────────────
PLAYER_MAX_HP = 100
PLAYER_MOVE_SPEED = 10          # units/s
PLAYER_DAMAGE = 1.5             # 탄당 대미지
PLAYER_FIRE_RATE = 5            # 초당 발사 수
PLAYER_RADIUS = 0.5             # 이동 충돌(벽 클램프)용 반경
PLAYER_HEIGHT = 1.8

# ── 대시 ─────────────────────────────────────────────────
DASH_DISTANCE = 10              # units
DASH_DURATION = 0.25            # s
DASH_SPEED = DASH_DISTANCE / DASH_DURATION  # 40 units/s
DASH_COOLDOWN = 1.0             # s

# ── 카메라 ────────────────────────────────────────────────
CAMERA_FOV = 60
CAMERA_ZOOM_FOV = 40
CAMERA_ZOOM_LERP_SPEED = 10     # FOV 보간 속도
CAMERA_DISTANCE = 6             # 캐릭터 뒤 거리
CAMERA_SHOULDER_OFFSET = 1.1    # 어깨 좌우 오프셋 (V키로 부호 전환)
CAMERA_SHOULDER_LERP_SPEED = 12 # 어깨 전환 보간 속도
CAMERA_PIVOT_HEIGHT = 1.6       # 회전 기준점 높이 (머리 근처)
CAMERA_WALL_MARGIN = 0.3        # 벽 충돌 보정 여유
CAMERA_MIN_DISTANCE = 0.8       # 벽 보정 시 최소 카메라 거리
CAMERA_PITCH_MIN = -50
CAMERA_PITCH_MAX = 70
MOUSE_SENSITIVITY = 40

# ── 사격 / 탄환 ───────────────────────────────────────────
BULLET_POOL_SIZE = 500
BULLET_SPEED = 60               # units/s
BULLET_RADIUS = 0.15            # 충돌 구 반경
BULLET_MAX_RANGE = 80           # 이 거리 비행 후 풀로 반환
AIM_RAY_DISTANCE = 200          # 크로스헤어 조준점 레이 길이
MUZZLE_HEIGHT = 1.4             # 총구 높이 (발 기준)
MUZZLE_FORWARD = 0.8            # 총구 전방 오프셋
MUZZLE_SIDE = 0.5               # 총구 어깨쪽 오프셋

# ── 아레나 ────────────────────────────────────────────────
ARENA_SIZE = 60                 # 바닥 한 변 길이
ARENA_WALL_HEIGHT = 8
ARENA_WALL_THICKNESS = 1

# ── HUD ──────────────────────────────────────────────────
HUD_HP_BAR_WIDTH = 0.4
HUD_BAR_HEIGHT = 0.03
HUD_DASH_BAR_WIDTH = 0.2
HUD_DASH_BAR_HEIGHT = 0.015
CROSSHAIR_SIZE = 0.008
