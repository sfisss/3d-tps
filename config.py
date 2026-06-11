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

# ── 스테이지 / 런 ─────────────────────────────────────────
STAGE_COUNT = 10
BOSS_HP_BASE = 1000             # 스테이지 1 보스 HP
BOSS_HP_FINAL_MULT = 100        # 스테이지 10 HP = BASE × 100 (지수 곡선)
STAGE_SCALE_BASE = 1.1          # 탄막 밀도·탄속·이동/공격 속도 = 1.1^(n-1) 배
LATE_PATTERN_STAGE = 6          # 이 스테이지 이상에서 보스 후반 패턴 활성화
RUN_LIVES = 2                   # 런 시작 목숨 (이후 영구 업그레이드로 최대 3 예정)
FINAL_STAGE_LIVES = 1           # 최종 스테이지 진입 시 강제 설정되는 목숨
STAGE_CLEAR_DELAY = 1.5         # 보스 처치 → 다음 스테이지 전환 대기 (s)
DEATH_ADVANCE_DELAY = 1.2       # 사망 → 다음 스테이지 전환 대기 (s)
STAGE_BANNER_TIME = 1.5         # 중앙 배너(STAGE n 등) 표시 시간 (s)
PLAYER_STAGE_SPAWN = (0, 0, -18)  # 스테이지 시작 시 플레이어 위치
BOSS_STAGE_SPAWN = (0, 0, 12)     # 보스 스폰 위치 (지면 기준)

# ── 보스 공통 ─────────────────────────────────────────────
BOSS_TELEGRAPH_TIME = 0.8       # 기본 공격 예고 시간 (s)
BOSS_FIRST_ATTACK_DELAY = 1.5   # 스폰 → 첫 패턴까지 대기 (s, 속도 배율로 단축)
BOSS_CONTACT_DAMAGE = 8         # 보스 몸체 접촉 대미지
BOSS_CONTACT_INTERVAL = 0.8     # 접촉 대미지 최소 간격 (s)
BOSS_BULLET_SPEED = 18          # 보스 탄환 기본 탄속 (스테이지 배율 적용 전)
BOSS_BULLET_RADIUS = 0.3        # 보스 탄환 충돌 구 반경
BOSS_DEATH_ANIM_TIME = 0.35     # 사망 연출(찌부러짐) 시간

# ── 슬라임 킹 ─────────────────────────────────────────────
SLIME_RADIUS = 2.2              # 본체 반경 (= 피격 판정 반경)
SLIME_MOVE_SPEED = 4            # 추적 이동 속도 (units/s, 배율 적용 전)
SLIME_JUMP_DAMAGE = 25          # 깔아뭉개기 착지 대미지
SLIME_JUMP_RADIUS = 4.5         # 착지 광역 피해 반경
SLIME_JUMP_AIRTIME = 0.9        # 점프 체공 시간 (s, 속도 배율로 단축)
SLIME_JUMP_HEIGHT = 7           # 점프 최고 높이
SLIME_JUMP_RECOVERY = 1.6       # 점프 후 다음 패턴까지 대기 (s)
SLIME_PUDDLE_COUNT = 3          # 점액 1회 살포 개수 (탄막 밀도 배율 적용)
SLIME_PUDDLE_RADIUS = 2.0       # 점액 장판 반경
SLIME_PUDDLE_DURATION = 6.0     # 점액 유지 시간 (s)
SLIME_PUDDLE_SLOW_MULT = 0.45   # 점액 위 플레이어 이동 속도 배율
SLIME_PUDDLE_SPREAD = 4.0       # 플레이어 주변 살포 반경
SLIME_PUDDLE_RECOVERY = 1.4     # 살포 후 다음 패턴까지 대기 (s)
SLIME_SLOW_LINGER = 0.15        # 점액에서 벗어난 뒤 슬로우 잔류 시간 (s)
SLIME_SPLIT_HP_RATIO = 0.5      # 이 HP 비율 이하에서 분열 (후반 패턴)
SLIME_MINI_COUNT = 2            # 분열체 수
SLIME_MINI_HP_FRACTION = 0.5    # 분열체 HP = 분열 시점 잔여 HP × 비율 (각각)
SLIME_MINI_SCALE = 0.55         # 본체 대비 분열체 크기 배율
SLIME_MINI_SPEED_MULT = 1.45    # 분열체 이동 속도 배율
SLIME_MINI_DAMAGE_MULT = 0.6    # 분열체 패턴 대미지 배율

# ── HUD ──────────────────────────────────────────────────
HUD_HP_BAR_WIDTH = 0.4
HUD_BAR_HEIGHT = 0.03
HUD_DASH_BAR_WIDTH = 0.2
HUD_DASH_BAR_HEIGHT = 0.015
CROSSHAIR_SIZE = 0.008
HUD_BOSS_BAR_WIDTH = 0.8        # 보스 HP 바 (화면 상단)
HUD_BOSS_BAR_HEIGHT = 0.022
HUD_LIVES_ICON_SIZE = 0.02      # 목숨 아이콘 크기
HUD_LIVES_MAX_ICONS = 3         # 목숨 아이콘 슬롯 수 (영구 업그레이드 대비)
