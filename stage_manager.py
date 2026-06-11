"""스테이지 진행(10스테이지 보스 러시) + 목숨/게임 오버 흐름 관리.

- 이번 작업에서는 모든 스테이지에 슬라임 킹을 재사용한다 (작업 4에서 10종으로 교체).
- 보스 처치 → 다음 스테이지 / 스테이지 10 처치 → 런 클리어.
- 사망(스테이지 1~9): 목숨 1 소모 후 즉시 다음 스테이지로 진행 (재도전 없음).
- 스테이지 10 진입: 목숨 강제 1. 차감된 목숨 수를 기록한다
  (작업 3의 재화 전환 보너스용: 차감 1개당 +5%).
- 목숨 0 → 게임 오버 → 스테이지 1부터 새 런.
"""

from ursina import Entity, Text, Vec3, color, destroy, time

import config
from boss_base import boss_max_hp
from bosses.slime_king import SlimeKing


class StageManager(Entity):
    def __init__(self, player, arena, bullet_pool,
                 on_game_over=None, on_run_clear=None, **kwargs):
        super().__init__(**kwargs)
        self.player = player
        self.arena = arena
        self.bullet_pool = bullet_pool
        self.on_game_over = on_game_over    # callable() — Game이 게임 오버 화면 표시
        self.on_run_clear = on_run_clear    # callable() — Game이 클리어 화면 표시

        self.hazard_root = Entity(parent=self)  # 점액 등 스테이지 한정 오브젝트

        self.stage = 1
        self.lives = config.RUN_LIVES
        self.final_lives_forfeited = 0  # 스테이지 10 진입 시 차감된 목숨 (작업 3에서 사용)
        self.bosses = []                # 살아 있는 보스 (분열 시 2체 이상)
        self.stage_boss_max_hp = boss_max_hp(1)  # HUD 보스 바 기준값

        self._pending_action = None     # 전환 대기 중 실행할 함수
        self._pending_timer = 0.0
        self._banner = Text(
            '', origin=(0, 0), position=(0, 0.18), scale=1.6,
            color=color.white, background=True, enabled=False,
        )
        self._banner_timer = 0.0

    # ── 런 / 스테이지 시작 ────────────────────────────────
    def start_run(self):
        self.lives = config.RUN_LIVES
        self.final_lives_forfeited = 0
        self.start_stage(1)

    def start_stage(self, n):
        self.stage = n
        self._pending_action = None
        self._clear_stage_objects()

        if n >= config.STAGE_COUNT:
            # 최종 스테이지: 목숨 강제 1, 차감분 기록 (작업 3 보너스: 1개당 +5%)
            self.final_lives_forfeited += max(0, self.lives - config.FINAL_STAGE_LIVES)
            self.lives = config.FINAL_STAGE_LIVES

        self.player.reset(Vec3(*config.PLAYER_STAGE_SPAWN))
        self.stage_boss_max_hp = boss_max_hp(n)
        boss = SlimeKing(
            n, self.player, self.arena, self.bullet_pool,
            hazard_parent=self.hazard_root,
            position=Vec3(*config.BOSS_STAGE_SPAWN),
        )
        self._track_boss(boss)
        self._show_banner(f'STAGE {n}/{config.STAGE_COUNT}')

    def _clear_stage_objects(self):
        self.bullet_pool.clear_active()
        for boss in list(self.bosses):
            boss.despawn()
        self.bosses = []
        for hazard in list(self.hazard_root.children):
            destroy(hazard)

    def _track_boss(self, boss):
        boss.on_defeated = self._on_boss_gone
        boss.on_split = self._on_boss_split
        self.bosses.append(boss)

    # ── 보스 이벤트 ───────────────────────────────────────
    def _on_boss_split(self, children):
        for child in children:
            self._track_boss(child)

    def _on_boss_gone(self, boss):
        if boss in self.bosses:
            self.bosses.remove(boss)
        if self.bosses or self._pending_action:
            return
        # 마지막 보스 처치 = 스테이지 클리어
        if self.stage >= config.STAGE_COUNT:
            if self.on_run_clear:
                self.on_run_clear()
        else:
            self._show_banner(f'STAGE {self.stage} CLEAR')
            self._schedule(lambda: self.start_stage(self.stage + 1),
                           config.STAGE_CLEAR_DELAY)

    # ── 사망 / 전환 ───────────────────────────────────────
    def update(self):
        if self._banner_timer > 0:
            self._banner_timer -= time.dt
            if self._banner_timer <= 0:
                self._banner.enabled = False

        if self._pending_action:
            self._pending_timer -= time.dt
            if self._pending_timer <= 0:
                action, self._pending_action = self._pending_action, None
                action()
            return

        if self.player.enabled and self.player.hp <= 0:
            self._handle_player_death()

    def _handle_player_death(self):
        self.player.enabled = False  # 사망 연출: 숨김 + 조작/피격 정지
        self.lives -= 1
        if self.lives <= 0:
            if self.on_game_over:
                self.on_game_over()
        else:
            # 스테이지 1~9 사망: 같은 스테이지 재도전 없이 즉시 다음으로
            self._show_banner('LIFE -1')  # 기본 폰트가 한글 미지원이라 ASCII 사용
            self._schedule(lambda: self.start_stage(self.stage + 1),
                           config.DEATH_ADVANCE_DELAY)

    def _schedule(self, action, delay):
        self._pending_action = action
        self._pending_timer = delay

    def _show_banner(self, message):
        self._banner.text = message
        self._banner.enabled = True
        self._banner_timer = config.STAGE_BANNER_TIME

    # ── HUD용 조회 ────────────────────────────────────────
    @property
    def boss_hp_ratio(self):
        if not self.bosses or self.stage_boss_max_hp <= 0:
            return 0.0
        return min(1.0, sum(b.hp for b in self.bosses) / self.stage_boss_max_hp)

    @property
    def boss_label(self):
        if not self.bosses:
            return ''
        name = self.bosses[0].boss_name
        if len(self.bosses) > 1:
            name += f' ×{len(self.bosses)}'
        return name
