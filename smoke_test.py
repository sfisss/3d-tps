"""헤드리스 스모크 테스트: 초기화, 탄환 풀, 충돌 반환, 대시를 검증한다.

GUI 없는 환경에서 `python smoke_test.py`로 실행.
"""

import math
import time as pytime

from ursina import Ursina, Vec3

import config


def main():
    app = Ursina(window_type='none')

    from main import Game, GameState

    game = Game()
    assert game.state == GameState.COMBAT

    # 몇 프레임 진행
    for _ in range(5):
        app.step()

    pool = game.bullet_pool
    assert len(pool.bullets) == config.BULLET_POOL_SIZE == 500

    # 250발을 사방으로 발사 → 200발 이상 동시 활성 확인
    for i in range(250):
        angle = i / 250 * 2 * math.pi
        direction = Vec3(math.cos(angle), 0.05, math.sin(angle))
        pool.spawn(Vec3(0, 1.5, 0), direction, config.PLAYER_DAMAGE)
    assert pool.active_count == 250, pool.active_count
    print(f'active bullets: {pool.active_count}')

    # 250발 활성 상태의 프레임 시간 측정 → 벽 충돌로 전부 풀 반환되는지 확인
    start = pytime.perf_counter()
    frames = 0
    while pool.active_count > 0 and frames < 5000:
        app.step()
        frames += 1
        if frames == 120:
            elapsed = pytime.perf_counter() - start
            print(f'120 frames @250 bullets: {elapsed:.2f}s ({120 / elapsed:.0f} fps)')
    print(f'frames until all returned: {frames}, active: {pool.active_count}')
    assert pool.active_count == 0
    assert len(pool.free) == 500

    # 대시: 0.25초 동안 10유닛 이동
    p = game.player
    start_pos = Vec3(p.position)
    p.try_dash()
    assert p.is_dashing
    frames = 0
    while p.is_dashing and frames < 5000:
        app.step()
        frames += 1
    dist = (p.position - start_pos).length()
    print(f'dash distance: {dist:.2f}')
    assert 9.0 <= dist <= 11.0, dist

    # 피격 인터페이스: 더미 타깃에 대미지 전달 확인
    from ursina import Entity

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
    frames = 0
    while bullet.enabled and frames < 5000:
        app.step()
        frames += 1
    print(f'target hp after hit: {target.hp}')
    assert target.hp == 10.0 - config.PLAYER_DAMAGE

    print('SMOKE TEST PASSED')


if __name__ == '__main__':
    main()
