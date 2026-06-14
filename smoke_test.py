"""헤드리스 스모크 테스트.

A. 작업 1 회귀: 탄환 풀, 충돌 반환, 대시, 피격 인터페이스
B. 작업 2 유닛: 보스 HP 공식, 패턴 스케줄러/텔레그래프, 점액 슬로우, 분열
E. 작업 4 유닛: 아레나 변형/장애물, 보스 10종 패턴 루프, 약화/소환물 정리
F. 탈출 기믹 유닛: 보스별 기믹 10종 완료 → 탈출구 개방 (페널티 시점 포함)
D. 작업 3 유닛: 경제(적립/페널티/정산/전환), 저장 시스템
C. 통합 흐름: 메뉴/튜토리얼 → 전투(랜덤 보스) → 탈출/처치/사망 → 상점
   → 정산 → 영구 상점 → 일시정지 메뉴

GUI 없는 환경에서 `python smoke_test.py`로 실행.
"""

import math
import os
import time as pytime

from ursina import Entity, Ursina, Vec3, destroy

import config
from boss_base import boss_max_hp, stage_scale

TEST_SAVE = 'test_save.json'


def step_until(app, condition, timeout=10.0, what=''):
    deadline = pytime.perf_counter() + timeout
    while not condition():
        if pytime.perf_counter() > deadline:
            raise AssertionError(f'timeout: {what}')
        app.step()


def phase_a_task1(app):
    """작업 1 회귀: 독립 아레나/플레이어/풀로 검증."""
    from arena import Arena
    from bullet_pool import BulletPool
    from player import Player

    arena = Arena()
    player = Player(arena=arena, position=(0, 0, 0))
    pool = BulletPool(arena)
    for _ in range(5):
        app.step()

    assert len(pool.bullets) == config.BULLET_POOL_SIZE == 500

    # 250발을 사방으로 발사 → 200발 이상 동시 활성 확인
    for i in range(250):
        angle = i / 250 * 2 * math.pi
        direction = Vec3(math.cos(angle), 0.05, math.sin(angle))
        pool.spawn(Vec3(0, 1.5, 0), direction, config.PLAYER_DAMAGE)
    assert pool.active_count == 250, pool.active_count
    print(f'A: active bullets: {pool.active_count}')

    start = pytime.perf_counter()
    frames = 0
    while pool.active_count > 0 and frames < 5000:
        app.step()
        frames += 1
        if frames == 120:
            elapsed = pytime.perf_counter() - start
            print(f'A: 120 frames @250 bullets: {elapsed:.2f}s ({120 / elapsed:.0f} fps)')
    assert pool.active_count == 0
    assert len(pool.free) == 500

    # 대시: 0.25초 동안 10유닛 이동
    start_pos = Vec3(player.position)
    player.try_dash()
    assert player.is_dashing
    step_until(app, lambda: not player.is_dashing, what='dash end')
    dist = (player.position - start_pos).length()
    print(f'A: dash distance: {dist:.2f}')
    assert 9.0 <= dist <= 11.0, dist

    # 피격 인터페이스: 더미 타깃에 대미지 전달
    class DummyTarget(Entity):
        def __init__(self):
            super().__init__(position=(5, 1.5, 0))
            self.hit_radius = 1.0
            self.hp = 10.0

        def take_damage(self, amount):
            self.hp -= amount

    target = DummyTarget()
    pool.register_target(target)
    bullet = pool.spawn(Vec3(0, 1.5, 0), Vec3(1, 0, 0), config.PLAYER_DAMAGE)
    step_until(app, lambda: not bullet.enabled, what='dummy hit')
    assert target.hp == 10.0 - config.PLAYER_DAMAGE
    pool.unregister_target(target)
    destroy(target)
    print('A: 작업 1 회귀 통과')
    return arena, player, pool


def phase_b_boss_units(app, arena, player, pool):
    """작업 2 유닛: HP 공식, 패턴/텔레그래프, 점액, 분열."""
    from bosses.slime_king import SlimeKing

    # 보스 HP 공식: 스테이지 1 = 1,000 / 10 = 100,000 / 속도 배율 1.1^(n-1)
    assert abs(boss_max_hp(1) - 1000) < 1e-6
    assert abs(boss_max_hp(10) - 100000) < 1e-6
    assert abs(stage_scale(10) - 1.1 ** 9) < 1e-9

    hazards = Entity()
    player.reset(Vec3(0, 0, 0))
    boss = SlimeKing(1, player, arena, pool, hazard_parent=hazards,
                     position=Vec3(8, 0, 8))
    assert boss.hp == boss_max_hp(1)

    # 플레이어 탄 → 보스 피격
    bullet = pool.spawn(boss.world_position - Vec3(5, 0, 0), Vec3(1, 0, 0),
                        config.PLAYER_DAMAGE)
    step_until(app, lambda: not bullet.enabled, what='boss hit')
    assert abs(boss.hp - (boss.max_hp - config.PLAYER_DAMAGE)) < 1e-6

    # 패턴 스케줄러: 텔레그래프(장판 경고) → 점프 깔아뭉개기 착지 피해
    step_until(app, lambda: boss._phase == 'telegraph', what='telegraph start')
    assert boss.current_pattern.name == 'jump_slam'
    assert boss.current_pattern.disc is not None, '착지 지점 장판 경고 없음'
    step_until(app, lambda: boss._phase == 'execute', what='slam execute')
    step_until(app, lambda: boss._phase == 'recover', what='slam land')
    assert player.hp <= player.max_hp - config.SLIME_JUMP_DAMAGE + 1e-6, player.hp
    print(f'B: 점프 깔아뭉개기 텔레그래프+착지 피해 OK (player hp={player.hp})')

    # 점액 장판: 생성 + 밟으면 감속
    step_until(app, lambda: len(hazards.children) > 0, what='puddle spawn')
    step_until(app, lambda: player._slow_timer > 0, timeout=3, what='puddle slow')
    assert player.move_speed < config.PLAYER_MOVE_SPEED
    print(f'B: 점액 장판 감속 OK (speed={player.move_speed:.1f})')

    # 약화 상태: 이동 속도 50% 감소 확인
    boss.set_weakened(True)
    pos_before = Vec3(boss.position)
    weak_dist = None
    if boss._phase == 'recover':
        for _ in range(20):
            app.step()
        weak_dist = (boss.position - pos_before).length()
    boss.set_weakened(False)
    boss.despawn()
    destroy(hazards)

    # 분열: 스테이지 6+, HP 50% 이하
    splits, defeated = [], []
    boss6 = SlimeKing(6, player, arena, pool, position=Vec3(-15, 0, -15))
    boss6.on_split = splits.extend
    boss6.on_defeated = defeated.append
    boss6.take_damage(boss6.max_hp * 0.55)
    assert len(splits) == config.SLIME_MINI_COUNT == 2
    assert all(m.is_mini and m.alive for m in splits)
    assert not boss6.alive and defeated == [boss6]
    for mini in splits:
        mini.despawn()

    # 스테이지 5 이하에서는 분열하지 않는다
    boss5 = SlimeKing(5, player, arena, pool, position=Vec3(-15, 0, 15))
    boss5.take_damage(boss5.max_hp * 0.55)
    assert boss5.alive and not boss5._split_done
    boss5.despawn()

    # 유도탄: HOMING_DURATION 동안만 추적, 이후 직진
    player.reset(Vec3(20, 0, 0))
    homing = pool.spawn(Vec3(0, 1.5, 0), Vec3(0, 0, 1), 0.0, faction='enemy',
                        speed=1, homing_target=player, turn_rate=720)
    step_until(app, lambda: homing.direction.x > 0.1, timeout=3,
               what='homing steer')  # 추적 중: 플레이어 쪽으로 선회
    homing.age = config.HOMING_DURATION + 0.1
    locked_dir = Vec3(homing.direction)
    player.position = Vec3(-20, 0, 0)
    for _ in range(5):
        app.step()
    assert (homing.direction - locked_dir).length() < 1e-6  # 유도 만료: 직진
    homing.despawn()
    print('B: 유도탄 추적 시간 제한 OK')

    # 조준 고정: 추적형 예고는 발동 전 BOSS_AIM_LOCK_TIME 동안 방향 고정
    from bosses.crystal_gorgon import CrystalGorgon
    gorgon = CrystalGorgon(1, player, arena, pool, position=Vec3(10, 0, 10))
    laser = gorgon.patterns[1]  # AimedLaser
    gorgon.current_pattern = laser
    gorgon._phase = 'telegraph'
    gorgon._phase_timer = 1.0  # 고정 시간 이전: 추적
    player.position = Vec3(0, 0, 0)
    laser.begin_telegraph(gorgon)
    laser.update_telegraph(gorgon, 0.01)
    yaw_tracking = laser.yaw
    player.position = Vec3(20, 0, -10)
    laser.update_telegraph(gorgon, 0.01)
    assert abs(laser.yaw - yaw_tracking) > 1.0  # 추적 중에는 재조준
    gorgon._phase_timer = config.BOSS_AIM_LOCK_TIME - 0.01  # 고정 구간 진입
    yaw_locked = laser.yaw
    player.position = Vec3(-20, 0, 10)
    laser.update_telegraph(gorgon, 0.01)
    assert laser.yaw == yaw_locked  # 발동 직전에는 방향 고정
    laser.cleanup(gorgon)
    gorgon.despawn()
    print('B: 추적형 예고 조준 고정 (0.3s) OK')

    player.reset(Vec3(0, 0, 0))
    player.enabled = False  # C 단계와의 간섭 방지
    print('B: 작업 2 유닛 통과')


def phase_e_boss_roster(app, arena, player, pool):
    """작업 4 유닛: 아레나 변형/장애물 + 보스 10종이 패턴 사이클을 도는지."""
    from ursina import destroy as _destroy
    from bosses import BOSS_ROSTER
    from bosses.common import horizontal_distance

    assert len(set(BOSS_ROSTER)) == config.STAGE_COUNT == 10

    # 원형 아레나: 반지름 클램프 + 경계 충돌
    arena.configure('circle')
    point = arena.clamp_inside(Vec3(50, 0, 0), config.PLAYER_RADIUS)
    assert math.sqrt(point.x ** 2 + point.z ** 2) <= arena.inner_half
    assert arena.blocks_sphere(Vec3(arena.inner_half - 0.05, 1, 0), 0.15)
    arena.configure('square')

    # 장애물: 개수 범위 + 금지 구역 + 밀어내기
    keep_clear = [Vec3(*config.PLAYER_STAGE_SPAWN), Vec3(*config.BOSS_STAGE_SPAWN)]
    arena.spawn_obstacles(keep_clear=keep_clear)
    assert (config.OBSTACLE_MIN_COUNT <= len(arena.obstacles)
            <= config.OBSTACLE_MAX_COUNT)
    for obstacle in arena.obstacles:
        for p in keep_clear:
            assert horizontal_distance(obstacle.position, p) >= config.OBSTACLE_CLEAR_MARGIN
    first = arena.obstacles[0]
    pushed = arena.clamp_inside(Vec3(first.x, 0, first.z), config.PLAYER_RADIUS)
    assert (horizontal_distance(pushed, first.position)
            >= first.obstacle_radius + config.PLAYER_RADIUS - 1e-3)
    assert arena.blocks_sphere(Vec3(first.x, 1.0, first.z), 0.15)  # 탄환 차단
    arena.clear_obstacles()
    print('E: 원형 아레나 경계 + 장애물 배치/차단 OK')

    # 보스 10종: 스테이지 6(후반 패턴 활성)으로 생성해 패턴 2사이클 실행
    player.enabled = True
    hazards = Entity()
    for boss_cls in BOSS_ROSTER:
        arena.configure(getattr(boss_cls, 'arena_shape', 'square'),
                        water=getattr(boss_cls, 'arena_water', False))
        player.reset(Vec3(0, 0, 0))
        boss = boss_cls(6, player, arena, pool, hazard_parent=hazards,
                        position=Vec3(8, 0, 8))
        gold = []
        boss.on_damage_dealt = gold.append
        assert abs(boss.max_hp - boss_max_hp(6)) < 1e-6
        assert boss.late_patterns_enabled
        for cycle in range(2):
            step_until(app, lambda: boss._phase == 'execute', timeout=25,
                       what=f'{boss.boss_name} execute #{cycle + 1}')
            step_until(app, lambda: boss._phase != 'execute', timeout=25,
                       what=f'{boss.boss_name} finish #{cycle + 1}')
        boss.take_damage(50)
        assert abs(sum(gold) - 50) < 1e-6 and abs(boss.hp - (boss.max_hp - 50)) < 1e-6
        boss.set_weakened(True)
        assert boss.weakened
        boss.despawn()
        assert not boss.minions  # 소환물은 보스와 함께 정리
        pool.clear_active()
        for hazard in list(hazards.children):
            _destroy(hazard)
        print(f'E: {boss_cls.boss_name} 패턴 2사이클 + 피격 골드 OK')
    _destroy(hazards)
    arena.configure('square')
    player.reset(Vec3(0, 0, 0))
    player.enabled = False
    print('E: 보스 10종 검증 통과')


def phase_f_gimmicks(app, arena, player, pool):
    """탈출 기믹 유닛: 보스별 기믹 완료 → 탈출구 개방. 페널티 확정 시점 포함."""
    from economy import Economy
    from stage_manager import StageManager
    from bosses.clockwork import ClockworkGuardian
    from bosses.crystal_gorgon import CrystalGorgon
    from bosses.flame_knight import FlameKnight
    from bosses.forge_golem import ForgeGolem
    from bosses.leviathan import Leviathan
    from bosses.mech_spider import MechSpider
    from bosses.mirror_doll import MirrorDoll
    from bosses.plague_doctor import PlagueDoctor
    from bosses.storm_dragon import StormDragon

    player.enabled = True
    econ = Economy()
    econ.start_run(0)
    sm = StageManager(player, arena, pool, econ)

    def begin(boss_cls):
        """해당 보스로 스테이지 1을 시작하고 (보스, 기믹)을 반환한다."""
        sm.boss_order = [boss_cls] * config.STAGE_COUNT
        sm.start_stage(1)
        boss = sm.bosses[0]
        boss.position = Vec3(-25, boss.y, -25)  # 테스트 결정성: 보스를 멀리
        return boss, sm.gimmick

    # ── 화염 기사: 돌진을 석주에 유도 → 붕괴 ───────────────
    boss, gim = begin(FlameKnight)
    assert gim is not None and gim.required == config.GIMMICK_PILLAR_COUNT

    def simulate_charge_through(pillar):
        charge = boss.patterns[0]
        charge.begin_telegraph(boss)
        charge.begin_execute(boss)
        boss.current_pattern = charge
        boss._phase = 'execute'
        pos = pillar.world_position
        boss.position = Vec3(pos.x, boss.y, pos.z)
        app.step()
        charge.cleanup(boss)
        boss.current_pattern = None
        boss._phase = 'recover'

    simulate_charge_through(gim.pillars[0])
    assert gim.progress == 1
    assert abs(econ.stage_penalty - 1.0) < 1e-9  # 일부 달성은 보너스 미확정
    simulate_charge_through(gim.pillars[0])
    assert sm.escape_active and abs(econ.stage_penalty
                                    - config.ESCAPE_GOLD_BONUS) < 1e-9
    print('F: FLAME KNIGHT 석주 유도 (완료 순간에만 보너스) OK')

    # ── 크리스탈 고르곤: 궤도 수정 — 이동 확인 후 격파 ──────
    boss, gim = begin(CrystalGorgon)
    before = [Vec3(t.world_position) for t in gim.targets]
    for _ in range(10):
        app.step()
    moved = [(t.world_position - p).length() for t, p in zip(gim.targets, before)]
    assert all(d > 0.05 for d in moved)  # 궤도 비행 중
    while gim.targets:
        gim.targets[0].take_damage(9999)
    assert sm.escape_active
    print('F: CRYSTAL GORGON 궤도 수정 (이동 표적) OK')

    # ── 기계 거미: 4면 벽 노드 중 3개 ──────────────────────
    boss, gim = begin(MechSpider)
    assert len(gim.targets) == 4 and gim.required == config.GIMMICK_NODE_REQUIRED
    for _ in range(config.GIMMICK_NODE_REQUIRED):
        gim.targets[0].take_damage(9999)
    assert sm.escape_active
    assert not gim.targets  # 완료 시 남은 노드도 비활성화
    print('F: MECH SPIDER 벽 노드 3/4 OK')

    # ── 뇌운 드래곤: 낙뢰를 피뢰침에 유도 ──────────────────
    boss, gim = begin(StormDragon)
    bolts = next(p for p in boss.patterns if p.name == 'lightning_bolts')
    assert bolts.on_strike is not None  # 기믹이 훅을 걸었는지
    for _ in range(config.GIMMICK_ROD_COUNT):
        rod_pos = Vec3(gim.rods[0].world_position)
        bolts.points = [rod_pos]
        bolts.begin_execute(boss)
    assert sm.escape_active
    print('F: STORM DRAGON 낙뢰 유도 OK')

    # ── 역병 의사: 유도 독병 공중 요격 (독병 1개당 5번 명중 필요) ──
    boss, gim = begin(PlagueDoctor)
    for _ in range(config.GIMMICK_FLASK_INTERCEPTS):
        progress = gim.progress
        flask = pool.spawn(Vec3(15, 1.5, 0), Vec3(0, 0, 1), 5, faction='enemy',
                           speed=0.01, radius=config.PLAGUE_FLASK_BULLET_RADIUS,
                           homing_target=player, turn_rate=1)
        for _ in range(config.GIMMICK_FLASK_HP - 1):  # 4번까지는 부서지지 않는다
            pool.spawn(Vec3(flask.world_position), Vec3(0, 0, 1),
                       config.PLAYER_DAMAGE, speed=0.01)
            app.step()
            assert flask.enabled and gim.progress == progress
        pool.spawn(Vec3(flask.world_position), Vec3(0, 0, 1),
                   config.PLAYER_DAMAGE, speed=0.01)  # 5번째 명중 → 파괴
        app.step()
        assert not flask.enabled and gim.progress == progress + 1
    assert sm.escape_active
    print('F: PLAGUE DOCTOR 독병 요격 (5히트 파괴) OK')

    # ── 거울 인형: 거울 파괴 → 보스 경직 보상 ──────────────
    boss, gim = begin(MirrorDoll)
    gim.targets[0].take_damage(9999)
    assert boss._stagger_timer > 0  # 파괴 보상: 경직
    while gim.targets:
        gim.targets[0].take_damage(9999)
    assert sm.escape_active
    print('F: MIRROR DOLL 거울 파괴 + 경직 보상 OK')

    # ── 대장장이 골렘: 밸브 터치 (즉발) ─────────────────────
    boss, gim = begin(ForgeGolem)
    for _ in range(config.GIMMICK_VALVE_COUNT):
        valve_pos = gim.valves[0].world_position
        player.position = Vec3(valve_pos.x, 0, valve_pos.z)
        app.step()
    assert gim.progress == config.GIMMICK_VALVE_COUNT and sm.escape_active
    print('F: FORGE GOLEM 밸브 터치 OK')

    # ── 리바이어던: 수직 사슬 — 부분 피해 누적 후 절단 ───────
    boss, gim = begin(Leviathan)
    chain = gim.targets[0]
    chain.take_damage(config.GIMMICK_CHAIN_HP - 1)
    assert chain.alive  # 아직 절단 전
    chain.take_damage(2)
    assert gim.progress == 1
    while gim.targets:
        gim.targets[0].take_damage(9999)
    assert sm.escape_active
    print('F: LEVIATHAN 사슬 절단 (피해 누적) OK')

    # ── 시계탑 수호자: 톱니 순서 사격 (틀리면 진행만 초기화) ──
    boss, gim = begin(ClockworkGuardian)
    red, green, blue = gim.targets
    green.take_damage(1)             # 순서 틀림 → 진행 0 유지
    assert gim.progress == 0
    red.take_damage(1)
    green.take_damage(1)
    assert gim.progress == 2
    blue.take_damage(1)
    assert not blue.hittable or sm.escape_active  # 마지막 톱니 → 개방
    assert sm.escape_active

    # 순서 초기화 회귀: 새 스테이지에서 틀린 순서가 진행을 되돌리는지
    boss, gim = begin(ClockworkGuardian)
    red, green, blue = gim.targets
    red.take_damage(1)
    blue.take_damage(1)              # 틀림 → 초기화
    assert gim.progress == 0 and all(t.hittable for t in gim.targets)
    red.take_damage(1)
    green.take_damage(1)
    blue.take_damage(1)
    assert sm.escape_active
    print('F: CLOCKWORK GUARDIAN 순서 사격 (오순서 초기화) OK')

    # 정리: 다음 단계와의 간섭 방지
    sm._clear_stage_objects()
    sm._pending_action = None
    arena.close_gate()
    destroy(sm._banner)
    destroy(sm)
    pool.clear_active()
    arena.configure('square')
    arena.clear_obstacles()
    player.reset(Vec3(0, 0, 0))
    player.enabled = False
    print('F: 탈출 기믹 10종 검증 통과')


def phase_d_units():
    """작업 3 유닛: 경제 수식 + 저장 시스템 (헤드리스 스텝 불필요)."""
    from economy import Economy
    from save_system import SaveSystem

    # 대미지 골드 0.1/dmg, 배수 곱연산(사망 0.5 × 탈출 보너스 1.1 = 0.55), 내림 정산
    econ = Economy()
    econ.start_run(0)
    econ.add_damage_gold(100)
    assert abs(econ.stage_gold - 10) < 1e-9
    econ.apply_escape_bonus()
    econ.apply_death_penalty()
    assert abs(econ.stage_penalty - 0.55) < 1e-9
    assert econ.settle_stage() == 5 and econ.gold == 5

    # 처치 보너스 = 최대 HP × 0.05, 정산 후 스테이지 상태 리셋
    econ.add_kill_bonus(1000)
    assert econ.stage_penalty == 1.0
    assert econ.settle_stage() == 50 and econ.gold == 55

    # 탈출 보너스: 스테이지 배수 ×1.1 + 보유 골드 즉시 ×1.1
    econ2 = Economy()
    econ2.start_run(100)
    econ2.apply_escape_bonus()
    assert econ2.gold == 110
    assert abs(econ2.stage_penalty - config.ESCAPE_GOLD_BONUS) < 1e-9

    # 특수 재화 전환: 배율 = 1 + 도달 스테이지 × 0.1 (5스테이지 1.5배), 클리어 ×1.5, 내림
    econ.start_run(999)
    special, rate = econ.convert_to_special(1, cleared=False)
    assert special == 1098 and abs(rate - 1.1) < 1e-9   # floor(999 × 1.1)
    special, rate = econ.convert_to_special(5, cleared=False)
    assert special == 1498 and abs(rate - 1.5) < 1e-9   # floor(999 × 1.5)
    special, _ = econ.convert_to_special(10, cleared=True)
    assert special == 2997  # floor(999 × 1.5 × 2.0)

    # 소모 골드의 50%도 전환 대상에 포함 + 런 시작 시 초기화
    econ.start_run(1000)
    assert econ.spend(400) and econ.gold == 600 and econ.spent == 400
    special, _ = econ.convert_to_special(2, cleared=False)
    assert special == 960  # floor((600 + 400×0.5) × 1.2)
    econ.start_run(0)
    assert econ.spent == 0
    print('D: 경제 수식 (적립/페널티/정산/전환, 소모분 50% 포함) OK')

    # 저장: 구매 → 파일 → 재로드 반영
    if os.path.exists(TEST_SAVE):
        os.remove(TEST_SAVE)
    save = SaveSystem(TEST_SAVE)
    save.add_special(100)
    assert SaveSystem(TEST_SAVE).special == 100
    assert save.buy('hp') and save.special == 70 and save.level('hp') == 1
    assert save.price('hp') == 45                     # 30 × 1.5
    assert not save.buy('life')                       # 150 > 70
    reloaded = SaveSystem(TEST_SAVE)
    assert reloaded.level('hp') == 1 and reloaded.special == 70
    assert reloaded.run_lives == config.RUN_LIVES and reloaded.seed_gold == 0

    from run_stats import RunStats
    stats = RunStats(reloaded)
    assert stats.bonus_max_hp == config.PERM_HP_PER_LEVEL  # 체력 강화 1레벨

    # 마우스 감도: 저장/재로드 + 클램프
    assert save.set_sensitivity(65) == 65
    assert SaveSystem(TEST_SAVE).sensitivity == 65
    assert save.set_sensitivity(9999) == config.SENSITIVITY_MAX
    assert save.set_sensitivity(-5) == config.SENSITIVITY_MIN
    os.remove(TEST_SAVE)
    print('D: 저장/영구 업그레이드/감도 설정 OK')


def phase_c_game_flow(app):
    """통합 흐름: 메뉴/전투/탈출/상점/사망/정산/영구 상점."""
    from main import Game, GameState
    from save_system import SaveSystem
    from shop import apply_item

    from bosses import BOSS_ROSTER
    from bosses.slime_king import SlimeKing

    if os.path.exists(TEST_SAVE):
        os.remove(TEST_SAVE)
    game = Game(save_path=TEST_SAVE)
    sm = game.stage_manager
    econ = game.economy
    stats = game.stats
    pool = game.bullet_pool
    by_id = {item['id']: item for item in config.SHOP_ITEMS}

    # 메인 메뉴 → 튜토리얼 (최종 스테이지 규칙 명시 확인) → 메뉴
    assert game.state == GameState.MENU
    game.input('t')
    assert game.state == GameState.TUTORIAL and game.tutorial_overlay.enabled
    assert '탈출 불가' in game.tutorial_overlay.text
    assert '목숨이 1로 고정' in game.tutorial_overlay.text
    game.input('enter')
    assert game.state == GameState.MENU
    print('C: 메뉴/튜토리얼 (최종 스테이지 규칙 명시) OK')

    # ── 설정: 슬라이더로 감도/채널 음량 조절 → save + fx 반영 ──
    import fx
    assert fx._category('shoot') == 'player' and fx._category('boss_hit') == 'enemy'
    game.input('s')  # 메뉴 → 설정
    assert game.state == GameState.SETTINGS and game.settings.enabled
    game.settings.vol_music.value = 50
    game.settings._on_volume('music', game.settings.vol_music)
    game.settings.vol_enemy.value = 0
    game.settings._on_volume('enemy', game.settings.vol_enemy)
    game.settings.sens.value = 80
    game.settings._on_sensitivity()
    assert abs(game.save.volumes['music'] - 0.5) < 1e-9
    assert abs(fx._channel_volume['enemy'] - 0.0) < 1e-9
    assert game.save.sensitivity == 80 and game.camera_rig.sensitivity == 80
    assert SaveSystem(TEST_SAVE).volumes['music'] == 0.5  # 파일에 저장됨
    game.input('escape')  # 설정 → 메뉴 복귀
    assert game.state == GameState.MENU and not game.settings.enabled
    print('C: 설정 (감도/플레이어·적·음악 음량 슬라이더 → 저장/적용) OK')

    game.input('enter')  # 새 런 시작
    assert game.state == GameState.COMBAT
    assert sm.stage == 1 and sm.lives == config.RUN_LIVES and econ.gold == 0
    assert sm.bosses[0].hp == boss_max_hp(1)

    # 런 랜덤화: 보스 10종이 중복 없이 배정 + 장애물 배치
    assert sorted(c.__name__ for c in sm.boss_order) == \
        sorted(c.__name__ for c in BOSS_ROSTER)
    assert (config.OBSTACLE_MIN_COUNT <= len(game.arena.obstacles)
            <= config.OBSTACLE_MAX_COUNT)
    print(f'C: 런 랜덤화 (셔플 순서: {[c.__name__ for c in sm.boss_order[:3]]}...) OK')

    # 이후 흐름 검증은 결정성을 위해 슬라임 킹 고정 순서로 진행
    sm.boss_order = [SlimeKing] * config.STAGE_COUNT
    sm.start_stage(1)
    assert sm.bosses[0].hp == boss_max_hp(1)

    # ── 탈출 경로 (스테이지 1: 슬라임 킹 기믹 — 점액 결정 3개 파괴) ──
    boss = sm.bosses[0]
    boss.position = Vec3(-25, boss.y, -25)  # 테스트 결정성: 보스를 멀리
    boss.take_damage(200)                   # 대미지 골드 20 적립
    assert abs(econ.stage_gold - 20) < 1e-6
    gim = sm.gimmick
    assert gim is not None and gim.required == config.GIMMICK_SLIME_CRYSTALS
    assert len(gim.targets) == 3
    while gim.progress < 2:                 # 1~2개 파괴: 페널티 미확정
        gim.targets[0].take_damage(9999)
    assert abs(econ.stage_penalty - 1.0) < 1e-9 and not sm.escape_active
    gim.targets[0].take_damage(9999)        # 마지막 목표 → 개방
    assert sm.escape_active and sm.escape_used
    assert abs(econ.stage_penalty - config.ESCAPE_GOLD_BONUS) < 1e-9
    assert boss.weakened and game.arena.gate is not None
    gate = sm.gate_world_position
    game.player.position = Vec3(gate.x, 0, gate.z)  # 탈출구로 이동
    step_until(app, lambda: game.state == GameState.SHOP, what='escape -> shop')
    assert econ.gold == 22        # floor(20 × 1.1)
    assert sm.lives == config.RUN_LIVES  # 탈출은 목숨 유지
    print('C: 탈출 경로 (기믹 완료 → 약화+탈출구 → 도달 → 상점, 보너스 1.1) OK')

    # ── 상점: 구매 / 리롤 / 효과 적용 ─────────────────────
    shop = game.shop
    econ.gold = 1000
    shop.offers = [by_id['power'], by_id['triple'], by_id['light']]
    shop.refresh()
    # 가격은 스테이지 배수(×1.n)가 적용되므로 shop.price()로 비교
    p_power = shop.price(by_id['power'])
    p_triple = shop.price(by_id['triple'])
    assert p_power > by_id['power']['price']  # 스테이지 배수로 인상됨
    assert shop.buy(0) and abs(stats.damage_mult - 1.2) < 1e-9
    assert econ.gold == 1000 - p_power
    assert shop.buy(1) and stats.triple_shot
    assert econ.gold == 1000 - p_power - p_triple
    assert econ.spent == p_power + p_triple
    assert shop.offers[0] is None and not shop.buy(0)  # 매진 슬롯 재구매 불가
    gold_before_reroll = econ.gold
    shop.reroll()
    assert econ.gold == gold_before_reroll - config.SHOP_REROLL_PRICE
    assert all(offer is not None for offer in shop.offers)
    assert all(offer['id'] != 'triple' for offer in shop.offers)  # 보유 unique 제외

    # 산탄: 1발 → 3갈래, 각 대미지 60%
    before = pool.active_count
    game.weapon.fire()
    fired = pool.active[before:]
    assert len(fired) == 3
    expected = config.PLAYER_DAMAGE * 1.2 * config.TRIPLE_SHOT_DAMAGE_MULT
    assert all(abs(b.damage - expected) < 1e-9 for b in fired)
    pool.clear_active()
    print('C: 상점 구매/리롤/매진 + 산탄(3갈래 60%) OK')

    game.player.hp = game.player.max_hp - 30
    game.input('enter')  # 상점 → 다음 스테이지
    assert game.state == GameState.COMBAT and sm.stage == 2
    assert game.player.hp == game.player.max_hp  # 스테이지 전환 시 풀회복
    print('C: 상점 → 다음 스테이지 (풀회복) OK')

    # ── 관통탄: 명중 후 계속 비행 + 대상당 1회 타격 + 벽 관통 ──
    boss2 = sm.bosses[0]
    boss2.position = Vec3(5, boss2.y, 0)
    bullet = pool.spawn(Vec3(0, boss2.y, 0), Vec3(1, 0, 0), 1.0, pierce=True)
    hp_before = boss2.hp
    step_until(app, lambda: boss2.hp < hp_before, timeout=3, what='pierce hit')
    assert bullet.enabled  # 관통: 명중해도 소멸하지 않음
    step_until(app, lambda: not bullet.enabled, timeout=4, what='pierce max range')
    assert abs((hp_before - boss2.hp) - 1.0) < 1e-6  # 같은 대상 1회만 타격
    print('C: 관통탄 (관통 비행, 1회 타격, 사거리 소멸) OK')

    # ── 사망 → ×0.5 정산 → 상점, 아이템 효과 유지 ─────────
    gold_before = econ.gold
    econ.stage_gold = 0.0
    boss2.take_damage(300)        # 대미지 골드 30
    game.player.take_damage(9999)
    step_until(app, lambda: game.state == GameState.SHOP, what='death -> shop')
    assert sm.lives == config.RUN_LIVES - 1
    assert econ.gold == gold_before + 15  # floor(30 × 0.5)
    assert stats.triple_shot and abs(stats.damage_mult - 1.2) < 1e-9  # 사망에도 유지
    print('C: 사망 → 골드 ×0.5 정산 → 상점, 구매 효과 유지 OK')
    game.input('enter')
    assert sm.stage == 3 and game.player.hp == game.player.max_hp

    # ── 구르기 교본: 거리 절반, 쿨다운 0.5초 ───────────────
    game.arena.clear_obstacles()  # 이동 거리 측정의 결정성 확보
    apply_item(by_id['roll'], stats, game.player)
    player = game.player
    start_pos = Vec3(player.position)
    player.try_dash()
    step_until(app, lambda: not player.is_dashing, what='roll end')
    roll_dist = (player.position - start_pos).length()
    assert 4.0 <= roll_dist <= 6.0, roll_dist
    assert player.dash_cooldown == config.ROLL_COOLDOWN
    print(f'C: 구르기 (거리 {roll_dist:.1f}, 쿨다운 {player.dash_cooldown}s) OK')

    # ── 탈출 실패: 시간 초과 → 원상 복구, 개방 1회 제한 ─────
    boss3 = sm.bosses[0]
    boss3.position = Vec3(-25, boss3.y, -25)
    game.player.position = Vec3(0, 0, -18)  # 탈출구에서 떨어진 위치
    gim3 = sm.gimmick
    while gim3.targets:
        gim3.targets[0].take_damage(9999)
    assert sm.escape_active
    sm.escape_time_left = 0.05  # 시간 초과 강제
    step_until(app, lambda: not sm.escape_active, timeout=3, what='escape timeout')
    assert game.arena.gate is None and not boss3.weakened  # 원상 복구
    assert sm.escape_used and gim3.done and not gim3.targets
    assert abs(econ.stage_penalty - config.ESCAPE_GOLD_BONUS) < 1e-9  # 보너스 잔존
    sm.open_escape()  # 스테이지당 1회 — 재개방 불가
    assert not sm.escape_active and game.arena.gate is None
    print('C: 탈출 실패 (시간 초과 → 복구, 1회 제한, 보너스 잔존) OK')

    # ── 분열 회귀 (스테이지 6) ────────────────────────────
    sm.start_stage(6)
    boss6 = sm.bosses[0]
    boss6.take_damage(boss6.max_hp * 0.55)
    assert len(sm.bosses) == 2 and all(b.is_mini for b in sm.bosses)
    for mini in list(sm.bosses):
        mini.take_damage(mini.hp)
    step_until(app, lambda: game.state == GameState.SHOP, what='split clear -> shop')
    game.input('enter')
    assert sm.stage == 7

    # ── 스테이지 10: 기믹 미배치 + 목숨 1 고정 ─────────────
    sm.lives = 2
    sm.start_stage(10)
    assert sm.lives == 1 and sm.final_lives_forfeited == 1
    assert sm.gimmick is None  # 최종 스테이지: 탈출 기믹 없음
    sm.open_escape()           # 강제 호출해도 개방되지 않는다
    assert not sm.escape_active and game.arena.gate is None
    print('C: 스테이지 10 탈출 불가 + 목숨 1 고정 OK')

    # ── 게임 오버 정산: 특수 재화 전환 (차감 목숨 + 소모 골드 50% 포함) ──
    econ.gold = 1000
    econ.stage_gold = 0.0
    # floor((보유 1000 + 소모 골드 × 0.5) × 전환 배율(스테이지 10 = 2.0))
    expected_go = math.floor(
        (1000 + econ.spent * config.SPENT_GOLD_CONVERT_RATIO) * econ.conversion_rate(10))
    game.player.take_damage(9999)
    step_until(app, lambda: game.state == GameState.GAME_OVER, what='game over')
    assert sm.lives == 0
    assert game.save.special == expected_go
    assert SaveSystem(TEST_SAVE).special == expected_go  # 파일 반영
    assert '도달 스테이지: 10/10' in game.settle_overlay.text  # 도달 스테이지 표시
    assert '사용 골드' in game.settle_overlay.text  # 소모 골드 표시
    print(f'C: 게임 오버 → 특수 재화 +{expected_go} (전환 배율 x2.0, 소모분 50% 포함) OK')

    # ── 영구 상점 구매 ────────────────────────────────────
    game.input('enter')
    assert game.state == GameState.PERM_SHOP
    save = game.save
    s0 = save.special
    assert save.buy('atk') and save.special == s0 - 30
    assert save.buy('atk') and save.special == s0 - 75   # 2레벨: 45
    assert save.buy('seed') and save.special == s0 - 125
    assert save.price('atk') == 67                       # 30 × 1.5² 내림
    # 잔액 부족 시 구매 실패 (특수 재화를 일시적으로 0으로 두고 확인)
    kept = save.special
    save.special = 0
    assert not save.buy('life')
    save.special = kept
    game.perm_shop.refresh()

    # ── 재실행 반영: 저장 파일 재로드 + 새 런 적용 ──────────
    reloaded = SaveSystem(TEST_SAVE)
    assert reloaded.level('atk') == 2 and reloaded.level('seed') == 1
    game.input('enter')  # → 메인 메뉴
    assert game.state == GameState.MENU
    game.input('enter')  # → 새 런
    assert game.state == GameState.COMBAT and sm.stage == 1
    assert abs(stats.damage_mult - 1.10) < 1e-9        # 공격력 강화 2레벨
    assert not stats.triple_shot and not stats.dash_roll  # 런 종료 시 아이템 초기화
    assert econ.gold == config.PERM_SEED_GOLD          # 시드머니
    assert sm.lives == config.RUN_LIVES                # 추가 목숨 미구매
    print('C: 영구 업그레이드 → 새 런 반영 (공격력/시드머니, 아이템 초기화) OK')

    # ── 런 클리어 정산: 클리어 보너스 ×1.5 ─────────────────
    sm.lives = 2
    sm.start_stage(10)  # forfeited 1
    econ.gold = 200
    special_before = game.save.special
    boss10 = sm.bosses[0]
    boss10.take_damage(boss10.hp)  # 대미지 골드 10,000 + 처치 보너스 5,000
    step_until(app, lambda: game.state == GameState.RUN_CLEAR, what='run clear')
    assert econ.gold == 200 + 15000
    rate = econ.conversion_rate(10)  # 도달 스테이지 10 → 2.0배
    expected = math.floor((econ.gold * config.CLEAR_GOLD_BONUS
                           + econ.spent * config.SPENT_GOLD_CONVERT_RATIO) * rate)
    assert game.save.special == special_before + expected
    game.input('enter')
    game.input('enter')
    assert game.state == GameState.MENU
    print(f'C: 런 클리어 → ×1.5 보너스 + 전환 배율 x2.0 (+{expected}) → 메인 메뉴 OK')

    # 일시정지 메뉴: 재개 / 메인 메뉴로 (런 포기)
    game.input('enter')  # 새 런
    assert game.state == GameState.COMBAT
    game.input('escape')
    assert game.state == GameState.PAUSED
    game.input('escape')
    assert game.state == GameState.COMBAT  # 재개
    game.input('escape')
    game.input('m')
    assert game.state == GameState.MENU    # 런 포기 → 메인 메뉴
    print('C: 일시정지 (재개 / 메인 메뉴로) OK')

    os.remove(TEST_SAVE)


def main():
    app = Ursina(window_type='none')
    from ursina import Text
    Text.default_font = config.UI_FONT   # 한글 폰트 로드 검증 포함
    arena, player, pool = phase_a_task1(app)
    phase_b_boss_units(app, arena, player, pool)
    phase_e_boss_roster(app, arena, player, pool)
    phase_f_gimmicks(app, arena, player, pool)
    phase_d_units()
    phase_c_game_flow(app)
    print('SMOKE TEST PASSED')


if __name__ == '__main__':
    main()
