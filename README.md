# 3D TPS 탄막 보스 러시 로그라이트

Python 3.10+ / Ursina Engine 기반 3D TPS 탄막 보스 러시 로그라이트.

## 실행

```bash
pip install -r requirements.txt
python main.py
```

```bash
python smoke_test.py   # 헤드리스 스모크 테스트 (GUI 불필요)
```

## 조작

| 입력 | 동작 |
|---|---|
| W A S D | 이동 (카메라 기준) |
| 마우스 | 에임 |
| 좌클릭 (홀드) | 자동 연사 |
| 우클릭 (홀드) | 줌 (FOV 60 → 40) |
| Left Shift | 대시 (구르기 교본 구매 시 구르기) |
| V | 카메라 어깨 좌/우 전환 |
| ESC | 일시정지 (재개 / [M] 메인 메뉴 / ←→ 마우스 감도 조절) |
| ENTER | 메뉴/상점/정산 화면 진행 |
| 1~4 / R | 상점 구매 / 리롤 |

## 게임 흐름

- **메인 메뉴**: 게임 시작 / 영구 업그레이드 / 튜토리얼 / 종료.
- 총 10스테이지 보스 러시. **런 시작 시 보스 10종이 중복 없이 셔플**되어
  배정된다 — 10번째 보스가 최대 스케일 + 전체 패턴의 최종 보스.
- 보스: 슬라임 킹, 화염 기사, 크리스탈 고르곤, 기계 거미, 뇌운 드래곤,
  역병 의사, 거울 인형, 대장장이 골렘, 심해어 리바이어던(원형+물),
  시계탑 수호자(원형). 모든 공격은 0.8초 텔레그래프를 가지며,
  **등장 스테이지 6 이상이면 후반 패턴이 추가**된다.
- 보스 HP = `1000 × 100^((n-1)/9)`, 속도/탄막 밀도 = `1.1^(n-1)` 배.
- 스테이지마다 장애물 4~8개가 랜덤 배치된다 (탈출 장치 위치는 고정).
- 모든 추적형 예고(조준 레이저, 연속 돌진, 수면 융기)는 발동 전 0.3초간
  방향이 고정되고, 유도탄은 2초 후 추적을 멈추고 직진한다.
- **스테이지 종료 = 처치 / 탈출 / 사망** — 모두 골드 정산 후 상점을 거쳐
  다음 스테이지로 진행.
  - **탈출 기믹**: 보스마다 다른 수행 목표가 발광 오브젝트로 배치된다
    (좌상단 HUD에 목표/진행도 표시). 완료 순간 보스 약화 + 랜덤 벽 탈출구
    개방 + 골드 ×0.8 확정, 20초 내 도달. 진행도는 스테이지 내 유지되고
    1~2개만 부순 상태에서는 페널티가 없다. 개방은 스테이지당 1회.
    **스테이지 10에서는 탈출 불가.**
    | 보스 | 탈출 기믹 |
    |---|---|
    | 슬라임 킹 | 점액 결정 3개 사격 파괴 |
    | 화염 기사 | 직선 돌진을 석주 2개에 유도해 붕괴 |
    | 크리스탈 고르곤 | 상공 궤도 비행 수정 3개 격파 |
    | 기계 거미 | 4면 벽 전력 노드 중 3개 파괴 |
    | 뇌운 드래곤 | 낙뢰를 피뢰침 2개에 유도 |
    | 역병 의사 | 유도 독병 3개 공중 요격 |
    | 거울 인형 | 거울 3개 파괴 (파괴 시 보스 1초 경직) |
    | 대장장이 골렘 | 냉각 밸브 3개 터치 (즉발) |
    | 심해어 리바이어던 | 수직 사슬 3개 사격 절단 (큰 표적) |
    | 시계탑 수호자 | 벽면 톱니 3개를 빨→초→파 순서로 사격 |
  - 골드: 대미지 1당 0.1 + 처치 보너스(최대 HP×0.05). 소환물 피해도 골드.
    페널티 곱연산 — 사망 ×0.5, 탈출 ×0.8.
- 목숨 2개(영구 업그레이드로 3개). **스테이지 10 진입 시 목숨 1로 고정.**
- 런 종료 시 (보유 골드 + 상점에서 쓴 골드의 50%)의 10%(+차감 목숨 ×5%,
  클리어 ×1.5는 보유분에만)가 특수 재화로 전환되어 `save.json`에 저장
  → 영구 업그레이드 구매. 마우스 감도 설정도 같은 파일에 저장된다.

## 파일 구조

```
main.py            진입점 + 상태 머신 (메뉴/튜토리얼/전투/상점/정산/영구 상점)
config.py          모든 밸런스 수치 + 상점/업그레이드 데이터 테이블
player.py          이동/HP/대시/디버프(감속·속박·중독)
camera_rig.py      3인칭 카메라 (어깨 전환, 줌, 벽 보정)
weapon.py          사격 (산탄/관통 등 능력치 반영)
bullet_pool.py     공용 탄환 풀 (유도/분열/정지·재가속/시간 구역)
arena.py           아레나 (사각/원형, 얕은 물, 장애물, 탈출구)
boss_base.py       보스 베이스 (패턴 스케줄러, 텔레그래프, 스케일링, 약화/경직)
bosses/            보스 10종 + common.py (공용 패턴/장판/소환물)
escape_gimmick.py  탈출 기믹 (보스별 수행 목표 10종 + 발광 표적 공통)
stage_manager.py   스테이지 루프, 런 랜덤화, 목숨, 탈출 흐름
economy.py         골드 적립/페널티/정산, 특수 재화 전환
shop.py            런 내 상점 + 영구 업그레이드 상점 UI
save_system.py     save.json 저장/로드, 영구 업그레이드
run_stats.py       런 한정 능력치 (영구 + 아이템 합산)
fx.py              파티클 이펙트 + 사운드 훅
ui/hud.py          HUD (크로스헤어/HP/보스 바/골드/목숨/탈출 UI)
smoke_test.py      헤드리스 검증 (회귀 + 보스 10종 + 통합 흐름)
```

## 밸런스 튜닝 가이드 (config.py)

| 조정 포인트 | 상수 |
|---|---|
| 난이도 곡선 | `BOSS_HP_BASE`, `BOSS_HP_FINAL_MULT`, `STAGE_SCALE_BASE` |
| 후반 패턴 시작 | `LATE_PATTERN_STAGE` |
| 플레이어 기본기 | `PLAYER_*`, `DASH_*` |
| 반응 시간 보장 | `BOSS_AIM_LOCK_TIME`, `HOMING_DURATION`, `BOSS_TELEGRAPH_TIME` |
| 카메라 / 감도 | `CAMERA_*`, `MOUSE_SENSITIVITY`, `SENSITIVITY_*` |
| 탈출 리스크/보상 | `ESCAPE_TIME_LIMIT`, `ESCAPE_GOLD_PENALTY`, `BOSS_WEAKEN_*` |
| 탈출 기믹 난이도 | `GIMMICK_*` (표적 HP/개수/판정 반경/궤도 속도) |
| 경제 속도 | `GOLD_PER_DAMAGE`, `KILL_BONUS_HP_RATIO`, `DEATH_GOLD_PENALTY` |
| 메타 성장 속도 | `SPECIAL_BASE_RATE`, `SPENT_GOLD_CONVERT_RATIO`, `CLEAR_GOLD_BONUS`, `PERM_*`, `PERM_UPGRADES` |
| 상점 아이템 | `SHOP_ITEMS` (가격/효과 데이터 테이블 — 항목 추가로 확장) |
| 보스별 수치 | `SLIME_*`, `FLAME_*`, `GORGON_*`, `SPIDER_*`, `DRAGON_*`, `PLAGUE_*`, `MIRROR_*`, `GOLEM_*`, `LEVIA_*`, `CLOCK_*` |
| 장애물 밀도 | `OBSTACLE_MIN_COUNT`, `OBSTACLE_MAX_COUNT` |

## 사운드

`assets/sfx/<이름>.wav` 파일을 넣으면 자동 재생된다 (없으면 무시).
훅 이름: `shoot, dash, player_hit, boss_hit, boss_death, minion_death,
explosion, summon, teleport, charge, slam, strike, volley, boss_shot,
thunder, wave, splash, vortex, shockwave, rage, time_zone, escape_open, buy`.
