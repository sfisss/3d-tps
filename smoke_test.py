"""헤드리스 스모크 테스트.

A. 작업 1 회귀: 탄환 풀, 충돌 반환, 대시, 피격 인터페이스
B. 작업 2 유닛: 보스 HP 공식, 패턴 스케줄러/텔레그래프, 점액 슬로우, 분열
C. 작업 2 흐름: 스테이지 전환, 사망→다음 스테이지, 게임 오버, 최종 스테이지
   목숨 고정, 런 클리어

GUI 없는 환경에서 `python smoke_test.py`로 실행.
"""

import math
import time as pytime

from ursina import Entity, Ursina, Vec3, destroy

import config
from boss_base import boss_max_hp, stage_scale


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
    print(f'A: HP 공식: s1={boss_max_hp(1):.0f}, s5={boss_max_hp(5):.0f}, s10={boss_max_hp(10):.0f}')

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
    print('B: 보스 피격 (탄환 on_hit) OK')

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
    expected_child_hp = boss6.max_hp * 0.45 * config.SLIME_MINI_HP_FRACTION
    assert all(abs(m.hp - expected_child_hp) < 1.0 for m in splits)
    assert not boss6.alive and defeated == [boss6]
    print('B: 분열 (스테이지 6, HP 50% 이하 → 중형 2체) OK')
    for mini in splits:
        mini.despawn()

    # 스테이지 5 이하에서는 분열하지 않는다
    boss5 = SlimeKing(5, player, arena, pool, position=Vec3(-15, 0, 15))
    boss5.take_damage(boss5.max_hp * 0.55)
    assert boss5.alive and not boss5._split_done
    boss5.set_weakened(True)  # 약화 인터페이스 스텁 (작업 3)
    assert boss5.weakened
    boss5.despawn()
    player.reset(Vec3(0, 0, 0))
    player.enabled = False  # C 단계와의 간섭 방지
    print('B: 작업 2 유닛 통과')


def phase_c_stage_flow(app):
    """작업 2 흐름: 스테이지/목숨/게임 오버/클리어."""
    from main import Game, GameState

    game = Game()
    sm = game.stage_manager
    assert game.state == GameState.COMBAT
    assert sm.stage == 1 and sm.lives == config.RUN_LIVES
    assert len(sm.bosses) == 1 and sm.bosses[0].hp == boss_max_hp(1)

    # 보스 처치 → 다음 스테이지 (HP 공식 적용 확인)
    sm.bosses[0].take_damage(sm.bosses[0].hp)
    step_until(app, lambda: sm.stage == 2 and sm.bosses, what='stage 2')
    assert abs(sm.bosses[0].hp - boss_max_hp(2)) < 1e-6
    print('C: 처치 → 스테이지 2 전환 OK')

    # 사망 → 목숨 1 소모 + 즉시 다음 스테이지 (재도전 없음)
    game.player.take_damage(9999)
    step_until(app, lambda: sm.stage == 3 and sm.bosses, what='death advance')
    assert sm.lives == 1 and game.player.hp == game.player.max_hp
    print('C: 사망 → 목숨 1 소모 → 스테이지 3 진행 OK')

    # 최종 스테이지 진입: 목숨 강제 1 + 차감분 기록
    sm.lives = 2
    sm.start_stage(10)
    assert sm.lives == 1 and sm.final_lives_forfeited == 1
    print('C: 스테이지 10 진입 → 목숨 1 고정, 차감 1 기록 OK')

    # 최종 스테이지 사망 → 즉시 게임 오버 → ENTER로 새 런
    game.player.take_damage(9999)
    step_until(app, lambda: game.state == GameState.GAME_OVER, what='game over')
    assert sm.lives == 0
    game.input('enter')
    assert game.state == GameState.COMBAT
    assert sm.stage == 1 and sm.lives == config.RUN_LIVES and sm.final_lives_forfeited == 0
    print('C: 게임 오버 → 새 런 재시작 OK')

    # 스테이지 6 분열 → 분열체 전멸 시 클리어
    sm.start_stage(6)
    boss = sm.bosses[0]
    boss.take_damage(boss.max_hp * 0.55)
    assert len(sm.bosses) == 2 and all(b.is_mini for b in sm.bosses)
    assert 'SLIME KING' in sm.boss_label and '×2' in sm.boss_label
    for mini in list(sm.bosses):
        mini.take_damage(mini.hp)
    step_until(app, lambda: sm.stage == 7 and sm.bosses, what='stage 7 after split')
    print('C: 스테이지 6 분열 → 전멸 → 스테이지 7 OK')

    # 스테이지 10 처치 → 런 클리어 → 재시작
    sm.start_stage(10)
    sm.bosses[0].take_damage(sm.bosses[0].hp)
    step_until(app, lambda: game.state == GameState.RUN_CLEAR, what='run clear')
    game.input('enter')
    assert game.state == GameState.COMBAT and sm.stage == 1
    print('C: 스테이지 10 처치 → 클리어 → 메인 흐름 재시작 OK')


def main():
    app = Ursina(window_type='none')
    arena, player, pool = phase_a_task1(app)
    phase_b_boss_units(app, arena, player, pool)
    phase_c_stage_flow(app)
    print('SMOKE TEST PASSED')


if __name__ == '__main__':
    main()
