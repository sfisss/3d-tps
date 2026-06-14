"""게임 밸런스/설정 상수. 모든 수치는 여기서만 정의한다."""

import os
import sys


def _writable_dir():
    """쓰기 가능 경로 기준: PyInstaller 빌드 시 exe 폴더, 평상시 현재 폴더.

    번들(_MEIPASS)은 읽기 전용/임시이므로 save.json은 exe 옆에 둬야 유지된다.
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return '.'


# ── 플레이어 ──────────────────────────────────────────────
PLAYER_MAX_HP = 100
PLAYER_MOVE_SPEED = 10          # units/s
PLAYER_DAMAGE = 3                # 탄당 대미지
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
CAMERA_DISTANCE = 7.5           # 캐릭터 뒤 거리
CAMERA_SHOULDER_OFFSET = 1.1    # 어깨 좌우 오프셋 (V키로 부호 전환)
CAMERA_SHOULDER_LERP_SPEED = 12 # 어깨 전환 보간 속도
CAMERA_PIVOT_HEIGHT = 2.5       # 회전 기준점 높이 — 머리보다 높게 두어
                                # 공중 보스를 조준해도 바닥 장판이 보이게 한다
CAMERA_WALL_MARGIN = 0.3        # 벽 충돌 보정 여유
CAMERA_MIN_DISTANCE = 0.8       # 벽 보정 시 최소 카메라 거리
CAMERA_PITCH_MIN = -50
CAMERA_PITCH_MAX = 70
MOUSE_SENSITIVITY = 40          # 기본값 — 일시정지 메뉴에서 조절, save.json에 저장
SENSITIVITY_MIN = 10
SENSITIVITY_MAX = 100
SENSITIVITY_STEP = 5            # 일시정지 메뉴 좌/우 키 1회당 증감량

# ── 사격 / 탄환 ───────────────────────────────────────────
BULLET_POOL_SIZE = 500
BULLET_SPEED = 60               # units/s
BULLET_RADIUS = 0.15            # 충돌 구 반경
BULLET_MAX_RANGE = 80           # 이 거리 비행 후 풀로 반환
HOMING_DURATION = 2.0           # 유도탄이 추적을 유지하는 시간 — 이후 직진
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
BOSS_AIM_LOCK_TIME = 0.3        # 추적형 예고(레이저/돌진/융기)의 발동 전 조준 고정 시간
BOSS_FIRST_ATTACK_DELAY = 1.5   # 스폰 → 첫 패턴까지 대기 (s, 속도 배율로 단축)
BOSS_PATTERN_RETRY_DELAY = 0.5  # 사용 가능한 패턴이 없을 때 재시도 대기 (s)
BOSS_CONTACT_DAMAGE = 8         # 보스 몸체 접촉 대미지
BOSS_CONTACT_INTERVAL = 0.8     # 접촉 대미지 최소 간격 (s)
BOSS_BULLET_SPEED = 18          # 보스 탄환 기본 탄속 (스테이지 배율 적용 전)
BOSS_BULLET_RADIUS = 0.3        # 보스 탄환 충돌 구 반경
BOSS_DEATH_ANIM_TIME = 0.35     # 사망 연출(찌부러짐) 시간
BOSS_DAMAGE_SCALE_BASE = 1.1    # 보스 공격력 = BASE^(n-1) 배 (스테이지마다 1.1배)
BOSS_BULLET_SPEED_SCALE_BASE = 1.2  # 보스 탄환 속도 = BASE^(n-1) 배 (스테이지마다 1.2배)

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
SLIME_MINI_HP_FRACTION = 0.5    # 분열체 HP = 본체 최대 HP × 비율 (둘 다 동일)
SLIME_MINI_SCALE = 0.55         # 본체 대비 분열체 크기 배율
SLIME_MINI_SPEED_MULT = 1.45    # 분열체 이동 속도 배율
SLIME_MINI_DAMAGE_MULT = 0.6    # 분열체 패턴 대미지 배율

# ── 장애물 (스테이지 진입 시 랜덤 배치) ─────────────────────
OBSTACLE_MIN_COUNT = 4
OBSTACLE_MAX_COUNT = 8
OBSTACLE_RADIUS_RANGE = (1.0, 1.8)   # 기둥 반경 범위
OBSTACLE_HEIGHT_RANGE = (2.0, 3.5)
OBSTACLE_CLEAR_MARGIN = 5.0          # 스폰/장치/탈출구 주변 배치 금지 반경
OBSTACLE_EDGE_MARGIN = 6.0           # 벽으로부터의 최소 거리

# ── 플레이어 디버프 / 장판 공통 ────────────────────────────
ROOT_DEFAULT_TIME = 1.5              # 속박(이동 불가) 기본 시간
POISON_DURATION = 4.0                # 중독 지속 시간
POISON_DAMAGE_TAKEN_MULT = 1.5       # 중독 시 받는 피해 배율
HAZARD_TICK_INTERVAL = 0.4           # 장판 지속 피해 틱 간격 (s)
HAZARD_SLOW_LINGER = 0.15            # 장판에서 벗어난 뒤 효과 잔류 시간 (s)

# ── 보스 2: 화염 기사 ──────────────────────────────────────
FLAME_RADIUS = 1.4
FLAME_MOVE_SPEED = 5
FLAME_CHARGE_DAMAGE = 22             # 직선 돌진
FLAME_CHARGE_SPEED = 28
FLAME_CHARGE_RANGE = 18
FLAME_CHARGE_WIDTH = 2.6             # 돌진 경로 판정 폭
FLAME_CHARGE_RECOVERY = 1.6          # 돌진은 참격과 교대 — 예고/회복 합산 약 5초
                                     # 주기로 돌아와 석주 기믹을 15초 내 2회 유도 가능
FLAME_RECHARGE_TELEGRAPH = 0.4       # 후반 연속 돌진 사이 재조준 예고
FLAME_SLASH_COUNT = 5                # 부채꼴 참격파 투사체 수
FLAME_SLASH_SPREAD = 60              # 부채꼴 전체 각도
FLAME_SLASH_DAMAGE = 10
FLAME_SLASH_SPEED = 22
FLAME_SLASH_RECOVERY = 1.4
FLAME_TRIPLE_CHARGES = 3             # 후반: 연속 돌진 횟수
FLAME_TRAIL_DPS = 12                 # 후반: 돌진 경로 화염 장판 초당 피해
FLAME_TRAIL_RADIUS = 1.3
FLAME_TRAIL_DURATION = 3.0
FLAME_TRAIL_SPACING = 2.5            # 장판 간격

# ── 보스 3: 크리스탈 고르곤 ────────────────────────────────
GORGON_RADIUS = 1.6
GORGON_MOVE_SPEED = 2.5
GORGON_CRYSTAL_COUNT = 4             # 유도 수정탄 수
GORGON_CRYSTAL_DAMAGE = 8
GORGON_CRYSTAL_SPEED = 10
GORGON_CRYSTAL_TURN_RATE = 90        # 유도 선회 속도 (도/s)
GORGON_CRYSTAL_RECOVERY = 1.6
GORGON_SPLIT_COUNT = 3               # 후반: 수정탄 만료 시 분열 수
GORGON_SPLIT_DAMAGE_MULT = 0.5
GORGON_LASER_DAMAGE = 30             # 조준 후 레이저 빔
GORGON_LASER_WIDTH = 1.2
GORGON_LASER_RANGE = 60
GORGON_LASER_CHARGE = 3.0            # 레이저 차징(예고) 시간 (s)
GORGON_LASER_RECOVERY = 2.0
GORGON_SWEEP_DURATION = 4.0          # 후반: 회전 레이저 지속
GORGON_SWEEP_TICK_DAMAGE = 10        # 회전 레이저 틱당 피해
GORGON_SWEEP_TICK = 0.4              # 피해 틱 간격
GORGON_SWEEP_TURN = 23               # 회전 속도 (도/s, 기존 70의 1/3)
GORGON_SWEEP_RECOVERY = 2.2

# ── 보스 4: 기계 거미 ──────────────────────────────────────
SPIDER_RADIUS = 1.5
SPIDER_MOVE_SPEED = 6
SPIDER_GUN_BULLETS = 20              # 기관총 탄막 (패턴당, 밀도 배율 적용)
SPIDER_GUN_DAMAGE = 4
SPIDER_GUN_SPEED = 16
SPIDER_GUN_INTERVAL = 0.07           # 연사 간격
SPIDER_GUN_SPREAD = 360              # 다방향 (회전 살포)
SPIDER_GUN_RECOVERY = 1.6
SPIDER_WEB_DAMAGE = 5                # 거미줄 속박탄
SPIDER_WEB_SPEED = 12
SPIDER_WEB_BULLET_RADIUS = 0.5
SPIDER_WEB_ROOT_TIME = 1.5           # 피격 시 이동 불가 시간
SPIDER_WEB_RECOVERY = 1.6
SPIDER_DIVE_DAMAGE = 24              # 후반: 벽 타기 후 내려찍기
SPIDER_DIVE_RADIUS = 3.5
SPIDER_DIVE_AIRTIME = 0.7
SPIDER_DIVE_HEIGHT = 10
SPIDER_DIVE_RECOVERY = 1.8
SPIDER_BOMB_COUNT = 2                # 후반: 자폭 거미 소환 수
SPIDER_BOMB_HP = 20
SPIDER_BOMB_SPEED = 7
SPIDER_BOMB_DAMAGE = 18
SPIDER_BOMB_BLAST_RADIUS = 2.2
SPIDER_BOMB_TRIGGER_RANGE = 1.4      # 이 거리 안에 들어오면 자폭 예고 시작
SPIDER_BOMB_FUSE = 0.8               # 자폭 예고 시간
SPIDER_BOMB_RECOVERY = 2.0

# ── 보스 5: 뇌운 드래곤 ────────────────────────────────────
DRAGON_RADIUS = 1.8
DRAGON_MOVE_SPEED = 5
DRAGON_FLY_HEIGHT = 6                # 체공 고도
DRAGON_BOLT_COUNT = 4                # 낙뢰 폭격 지점 수
DRAGON_BOLT_DAMAGE = 18
DRAGON_BOLT_RADIUS = 2.2
DRAGON_BOLT_SPREAD = 5.0
DRAGON_BOLT_RECOVERY = 1.6
DRAGON_BREATH_BULLETS = 10           # 브레스 직선 탄막 (밀도 배율 적용)
DRAGON_BREATH_DAMAGE = 6
DRAGON_BREATH_SPEED = 20
DRAGON_BREATH_INTERVAL = 0.12
DRAGON_BREATH_RECOVERY = 1.6
DRAGON_STORM_DAMAGE = 35             # 후반: 전역 낙뢰 폭풍
DRAGON_STORM_SAFE_RADIUS = 4.0       # 유일 안전지대 반경
DRAGON_STORM_TELEGRAPH = 3.0    # 전역 낙뢰 예고(회피 가능 시간, s)
DRAGON_STORM_RECOVERY = 2.5

# ── 보스 6: 역병 의사 ──────────────────────────────────────
PLAGUE_RADIUS = 1.3
PLAGUE_MOVE_SPEED = 3.5
PLAGUE_CLOUD_COUNT = 3               # 독안개 장판 수
PLAGUE_CLOUD_DPS = 8
PLAGUE_CLOUD_RADIUS = 2.5
PLAGUE_CLOUD_DURATION = 5.0
PLAGUE_CLOUD_SPREAD = 5.0
PLAGUE_CLOUD_RECOVERY = 1.8
PLAGUE_CLOUD_CHASE_SPEED = 2.0       # 후반: 독안개가 플레이어 추적
PLAGUE_FLASK_DAMAGE = 12             # 느린 유도 독병
PLAGUE_FLASK_SPEED = 8
PLAGUE_FLASK_TURN_RATE = 60
PLAGUE_FLASK_BULLET_RADIUS = 0.45
PLAGUE_FLASK_RECOVERY = 1.4

# ── 보스 7: 거울 인형 ──────────────────────────────────────
MIRROR_RADIUS = 1.0
MIRROR_MOVE_SPEED = 6
MIRROR_COPY_DURATION = 1.5           # 카피 사격 지속
MIRROR_COPY_DAMAGE_MULT = 0.0        # 거울 인형 카피 사격 대미지 (0 = 피격 무피해)
MIRROR_COPY_FIRE_RATE_MULT = 0.5     # 플레이어 기본 연사 속도 대비 배율 (절반)
MIRROR_COPY_BULLET_SPEED = 30
MIRROR_COPY_RECOVERY = 1.5
MIRROR_TELEPORT_RANGE = 8            # 플레이어 주변 순간이동 거리
MIRROR_TELEPORT_RECOVERY = 1.0
MIRROR_CLONE_COUNT = 2               # 후반: 분신 수 (1발에 소멸)
MIRROR_CLONE_HP = 0.1
MIRROR_CLONE_SPACING = 4.0           # 본체/분신 배치 반경
MIRROR_CLONE_RECOVERY = 2.0

# ── 보스 8: 대장장이 골렘 ──────────────────────────────────
GOLEM_RADIUS = 2.4
GOLEM_MOVE_SPEED = 2
GOLEM_WAVE_DAMAGE = 20               # 지면 충격파 (링 확산)
GOLEM_WAVE_SPEED = 14                # 링 확산 속도
GOLEM_WAVE_BAND = 1.4                # 링 판정 두께
GOLEM_WAVE_MAX_RADIUS = 18
GOLEM_WAVE_RECOVERY = 2.0
GOLEM_WAVE_CHAIN_DELAY = 0.5         # 분노: 2연속 충격파 간격
GOLEM_LAVA_COUNT = 4                 # 용암 분출 지점 수
GOLEM_LAVA_DAMAGE = 16
GOLEM_LAVA_RADIUS = 2.2
GOLEM_LAVA_DPS = 10                  # 잔류 용암 장판 초당 피해
GOLEM_LAVA_DURATION = 3.0
GOLEM_LAVA_SPREAD = 7.0
GOLEM_LAVA_RECOVERY = 1.8
GOLEM_RAGE_HP_RATIO = 0.3            # 후반: 분노 모드 발동 HP 비율
GOLEM_RAGE_SPEED_MULT = 1.5          # 분노: 공격 속도 배율

# ── 보스 9: 심해어 리바이어던 ──────────────────────────────
LEVIA_RADIUS = 2.0
LEVIA_MOVE_SPEED = 4
LEVIA_RUSH_DAMAGE = 26               # 잠행 후 돌진(융기)
LEVIA_RUSH_RADIUS = 3.0
LEVIA_RUSH_RECOVERY = 1.8
LEVIA_COLUMN_BULLETS = 16            # 물기둥 탄막 (방사형, 밀도 배율 적용)
LEVIA_COLUMN_DAMAGE = 7
LEVIA_COLUMN_SPEED = 14
LEVIA_COLUMN_WAVES = 2
LEVIA_COLUMN_WAVE_DELAY = 0.4
LEVIA_COLUMN_RECOVERY = 1.6
LEVIA_WAVE_DAMAGE = 30               # 후반: 해일 (아레나 절반)
LEVIA_WAVE_TELEGRAPH = 1.4
LEVIA_WAVE_RECOVERY = 2.2
LEVIA_VORTEX_DURATION = 3.0          # 후반: 소용돌이
LEVIA_VORTEX_PULL = 6                # 끌어당김 속도 (units/s)
LEVIA_VORTEX_RADIUS = 12
LEVIA_VORTEX_DPS = 6
LEVIA_VORTEX_RECOVERY = 2.0

# ── 보스 10: 시계탑 수호자 ─────────────────────────────────
CLOCK_RADIUS = 1.8
CLOCK_MOVE_SPEED = 2.5
CLOCK_BARRAGE_BULLETS = 14           # 느린 대형 탄막 (웨이브당, 밀도 배율 적용)
CLOCK_BARRAGE_WAVES = 3
CLOCK_BARRAGE_DAMAGE = 9
CLOCK_BARRAGE_SPEED = 7
CLOCK_BARRAGE_BULLET_RADIUS = 0.6
CLOCK_BARRAGE_WAVE_DELAY = 0.5
CLOCK_BARRAGE_SPIN = 12              # 웨이브 간 회전 오프셋 (도)
CLOCK_BARRAGE_RECOVERY = 2.0
CLOCK_ZONE_RADIUS = 5.0              # 시간 가속/감속 구역
CLOCK_ZONE_DURATION = 6.0
CLOCK_ZONE_SLOW = 0.5                # 감속 구역 배율 (플레이어·탄)
CLOCK_ZONE_HASTE = 1.6               # 가속 구역 배율
CLOCK_ZONE_RECOVERY = 1.6
CLOCK_FREEZE_AFTER = 0.5             # 후반: 발사 후 정지까지 시간
CLOCK_FREEZE_DURATION = 1.2          # 정지 시간 → 일제 재가속

# ── 탈출 시스템 ───────────────────────────────────────────
ESCAPE_TIME_LIMIT = 20.0         # 탈출 제한 시간 (s) = 보스 약화 지속 시간
ESCAPE_GATE_RADIUS = 2.5         # 탈출구 도달 판정 반경
ESCAPE_GATE_SIZE = (5, 5)        # 탈출구 표시 크기 (폭, 높이)
BOSS_WEAKEN_ATTACK_MULT = 0.5    # 약화: 공격 빈도 50% 감소
BOSS_WEAKEN_SPEED_MULT = 0.5     # 약화: 이동 속도 50% 감소
BOSS_WEAKEN_DAMAGE_TAKEN_MULT = 1.5  # 약화: 받는 피해 +50% (탈출 기믹 발동 중)

# ── 탈출 기믹 (보스별 수행 목표 — escape_gimmick.py) ────────
# 기믹 오브젝트는 발광으로 구분되고 보스 조준 사선 밖(가장자리/벽면/상공)에
# 배치된다. 골드 페널티(×0.8)는 마지막 목표 달성(탈출구 개방) 순간 확정.
GIMMICK_EDGE_MARGIN = 3.0        # 가장자리 띠 배치: 벽에서 이 거리 (장애물 금지 띠 안)
GIMMICK_TARGET_HP = 9            # 사격 표적 기본 HP (기본 공격력 3발)
GIMMICK_SLIME_CRYSTALS = 3       # 슬라임 킹: 점액 결정
GIMMICK_PILLAR_COUNT = 2         # 화염 기사: 낡은 석주 (돌진 충돌로 붕괴)
GIMMICK_PILLAR_RADIUS = 1.2      # 석주 돌진 충돌 판정 반경
GIMMICK_ORBIT_COUNT = 3          # 크리스탈 고르곤: 궤도 비행 부유 수정
GIMMICK_ORBIT_RADIUS = 18        # 궤도 반경
GIMMICK_ORBIT_HEIGHT = 7         # 궤도 고도
GIMMICK_ORBIT_SPEED = 40         # 궤도 각속도 (도/s)
GIMMICK_NODE_REQUIRED = 3        # 기계 거미: 4면 벽 전력 노드 중 파괴 수
GIMMICK_ROD_COUNT = 2            # 뇌운 드래곤: 피뢰침
GIMMICK_ROD_CATCH_RADIUS = 2.5   # 낙뢰 지점이 이 거리 안이면 피뢰침 적중
GIMMICK_FLASK_INTERCEPTS = 3     # 역병 의사: 독병 공중 요격 수
GIMMICK_FLASK_HP = 5             # 독병 1개를 부수는 데 필요한 명중 수
GIMMICK_MIRROR_COUNT = 3         # 거울 인형: 거울
GIMMICK_MIRROR_STUN = 1.0        # 거울 파괴 보상: 보스 경직 (s)
GIMMICK_VALVE_COUNT = 3          # 대장장이 골렘: 냉각 밸브 (터치 즉발)
GIMMICK_VALVE_RADIUS = 1.8       # 밸브 터치 판정 반경
GIMMICK_CHAIN_COUNT = 3          # 리바이어던: 수직 사슬
GIMMICK_CHAIN_HP = 15            # 사슬 HP — 표적이 커서 속사로 끊는다 (기본 5발)
GIMMICK_CHAIN_RADIUS = 1.3       # 사슬 피격 반경 (큰 표적)
GIMMICK_GEAR_COUNT = 3           # 시계탑 수호자: 톱니 (빨→초→파 순서 사격)

# ── 경제 (골드: 런 내 재화) ────────────────────────────────
GOLD_PER_DAMAGE = 0.1            # 보스에게 입힌 대미지 1당 골드
KILL_BONUS_HP_RATIO = 0.05       # 처치 보너스 = 보스 최대 HP × 비율
DEATH_GOLD_PENALTY = 0.5         # 사망: 해당 스테이지 골드 배율
ESCAPE_GOLD_BONUS = 1.1          # 탈출 기믹 완료: 해당 스테이지 골드 배율 (보너스, 곱연산)
ESCAPE_HELD_GOLD_BONUS = 1.1     # 탈출 시 보유 골드에 곱하는 보너스 배율

# ── 특수 재화 (영구 재화) ──────────────────────────────────
SPECIAL_STAGE_RATE_STEP = 0.1            # 전환 배율 = 1 + 도달 스테이지 × 0.1 (5스테이지 → 1.5배)
CLEAR_GOLD_BONUS = 1.5                   # 클리어 시 보유 골드 배율 (전환 전 적용)
SPENT_GOLD_CONVERT_RATIO = 0.5           # 상점에서 쓴 골드 중 전환 대상에 포함되는 비율

# ── 런 내 상점 (발라트로 방식) ──────────────────────────────
SHOP_SLOTS = 3
SHOP_REROLL_PRICE = 50
SHOP_PRICE_STAGE_STEP = 0.1      # 아이템 가격 배수 = 1 + STEP × (현재 스테이지 / 2)
ROLL_DISTANCE_MULT = 0.5         # 구르기: 대시 거리 절반
ROLL_COOLDOWN = 0.5              # 구르기 쿨다운 (s)
PIERCE_DAMAGE_BONUS = 1.1        # 관통탄: 대미지 +10%
TRIPLE_SHOT_DAMAGE_MULT = 0.6    # 산탄: 갈래당 대미지 60%
TRIPLE_SHOT_SPREAD_DEG = 6       # 산탄 좌우 퍼짐 각도

# 상점 아이템 정의 (데이터 주도 — 항목 추가로 확장)
SHOP_ITEMS = [
    {'id': 'power',  'name': '공격력 강화', 'desc': '공격력 +20% (중첩)',            'price': 75,
     'unique': False, 'effect': {'type': 'mult', 'stat': 'damage_mult', 'value': 1.2}},
    {'id': 'rapid',  'name': '연사 강화',   'desc': '연사 속도 +15% (중첩)',         'price': 75,
     'unique': False, 'effect': {'type': 'mult', 'stat': 'fire_rate_mult', 'value': 1.15}},
    {'id': 'vital',  'name': '단련',        'desc': '최대 체력 +25 (즉시 +25 회복)', 'price': 50,
     'unique': False, 'effect': {'type': 'max_hp', 'value': 25}},
    {'id': 'light',  'name': '경량화',      'desc': '이동 속도 +10%',                'price': 60,
     'unique': False, 'effect': {'type': 'mult', 'stat': 'move_speed_mult', 'value': 1.1}},
    {'id': 'roll',   'name': '전투 구르기', 'desc': '대시->구르기: 거리 절반, 쿨 0.5초', 'price': 100,
     'unique': True,  'effect': {'type': 'flag', 'stat': 'dash_roll'}},
    {'id': 'pierce', 'name': '관통탄',      'desc': '벽/소환물 관통, 대미지 +10%',   'price': 125,
     'unique': True,  'effect': {'type': 'pierce'}},
    {'id': 'triple', 'name': '산탄',        'desc': '3갈래 발사, 각 60% 대미지',     'price': 125,
     'unique': True,  'effect': {'type': 'flag', 'stat': 'triple_shot'}},
]

# ── 영구 업그레이드 + 저장 ─────────────────────────────────
SAVE_PATH = os.path.join(_writable_dir(), 'save.json')  # exe 빌드 시 exe 폴더에 저장
PERM_ATK_PER_LEVEL = 0.05        # 공격력 +5%/레벨
PERM_HP_PER_LEVEL = 10           # 최대 HP +10/레벨
PERM_EXTRA_LIVES = 1             # 추가 목숨: 최대 목숨 2 → 3
PERM_SEED_GOLD = 100             # 시드머니: 런 시작 골드 +100/구매

# 영구 업그레이드 정의 (max_level=None은 무제한)
PERM_UPGRADES = [
    {'id': 'atk',  'name': '공격력 강화', 'desc': '레벨당 대미지 +5%',   'max_level': 10,
     'base_price': 30, 'price_mult': 1.5},
    {'id': 'hp',   'name': '체력 강화',   'desc': '레벨당 최대 체력 +10', 'max_level': 10,
     'base_price': 30, 'price_mult': 1.5},
    {'id': 'life', 'name': '추가 목숨',   'desc': '최대 목숨 2 -> 3',     'max_level': 1,
     'base_price': 150, 'price_mult': 1.0},
    {'id': 'seed', 'name': '시드머니',    'desc': '시작 골드 +100',       'max_level': None,
     'base_price': 50, 'price_mult': 1.0},
]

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
HUD_ARROW_RADIUS_X = 0.55       # 탈출구 방향 화살표 궤도 (화면 가장자리)
HUD_ARROW_RADIUS_Y = 0.38

# ── 폰트 (한글 표시용) ─────────────────────────────────────
UI_FONT = 'assets/fonts/NanumGothic.ttf'  # 게임 내 모든 Text 기본 폰트

# ── 사운드 (game_sound/<파일>.mp3, fx.py가 훅→파일로 매핑) ──
SOUND_DIR = 'game_sound'        # mp3 에셋 폴더 (cwd 기준)
SFX_VOLUME = 0.7                # 효과음 기본 볼륨
BGM_VOLUME = 0.35               # 배경음악 볼륨 (효과음보다 낮게)
BGM_COMBAT_TRACKS = ('game1', 'game2', 'game3')  # 전투 BGM 후보 (런마다 랜덤)
BGM_MENU_TRACK = 'lobby'        # 메인 메뉴 BGM
