"""스테이지 진행(10스테이지 보스 러시) + 목숨/탈출/경제 흐름 관리.

- 스테이지 종료 경로: 처치 / 탈출 / 사망 — 모두 골드 정산 후 상점으로
  이어진다 (on_stage_complete). 최종 스테이지 처치는 런 클리어.
- 탈출 장치: 스테이지당 1개·1회, E키 3초 홀드로 작동. 작동 시 보스 약화,
  4면 벽 중 랜덤 1곳에 탈출구 개방, 골드 정산 ×0.8 확정.
  제한 시간 20초 내 도달 시 목숨 유지로 스테이지 종료, 초과 시 원상 복구.
  스테이지 10에서는 장치 비활성화.
- 사망(스테이지 1~9): 골드 ×0.5 정산, 목숨 1 소모 후 다음 스테이지.
- 스테이지 10 진입: 목숨 강제 1, 차감 수 기록(재화 전환 보너스 +5%/개).
- 목숨 0 → 게임 오버.
"""

import random

from ursina import Entity, Text, Vec3, color, destroy, held_keys, time

import config
import fx
from arena import GATE_DIRECTIONS
from boss_base import boss_max_hp
from bosses import BOSS_ROSTER
from bosses.slime_king import SlimeKing


class StageManager(Entity):
    def __init__(self, player, arena, bullet_pool, economy,
                 on_stage_complete=None, on_game_over=None, on_run_clear=None,
                 **kwargs):
        super().__init__(**kwargs)
        self.player = player
        self.arena = arena
        self.bullet_pool = bullet_pool
        self.economy = economy
        self.on_stage_complete = on_stage_complete  # callable(다음 스테이지) — 상점 진입
        self.on_game_over = on_game_over            # callable() — 게임 오버 정산 화면
        self.on_run_clear = on_run_clear            # callable() — 클리어 정산 화면

        self.hazard_root = Entity(parent=self)  # 점액 등 스테이지 한정 오브젝트

        self.stage = 1
        self.lives = config.RUN_LIVES
        self.final_lives_forfeited = 0  # 스테이지 10 진입 시 차감된 목숨 (전환 보너스용)
        self.bosses = []                # 살아 있는 보스 (분열 시 2체 이상)
        self.stage_boss_max_hp = boss_max_hp(1)  # HUD 보스 바 기준값
        # 런 시작 시 셔플로 교체된다 (기본값: 스테이지 직접 시작용)
        self.boss_order = [SlimeKing] * config.STAGE_COUNT

        # 탈출 장치 상태
        self.escape_used = False        # 스테이지당 1회만
        self.escape_active = False
        self.escape_charge = 0.0
        self.escape_time_left = 0.0
        self.player_near_device = False

        self._pending_action = None     # 전환 대기 중 실행할 함수
        self._pending_timer = 0.0
        self._banner = Text(
            '', origin=(0, 0), position=(0, 0.18), scale=1.6,
            color=color.white, background=True, enabled=False,
        )
        self._banner_timer = 0.0

    # ── 런 / 스테이지 시작 ────────────────────────────────
    def start_run(self, lives=config.RUN_LIVES):
        self.lives = lives
        self.final_lives_forfeited = 0
        # 보스 10종을 중복 없이 셔플해 스테이지 1~10에 배정.
        # 10번째 보스가 최대 스케일 + 전체 패턴의 "최종 보스"가 된다.
        self.boss_order = random.sample(BOSS_ROSTER, config.STAGE_COUNT)
        self.start_stage(1)

    def start_stage(self, n):
        self.stage = n
        self._pending_action = None
        self._clear_stage_objects()
        self.economy.start_stage()

        # 보스에 맞춰 아레나 변형 + 장애물 랜덤 배치 (탈출 장치 위치는 고정)
        boss_cls = self.boss_order[n - 1]
        self.arena.configure(getattr(boss_cls, 'arena_shape', 'square'),
                             water=getattr(boss_cls, 'arena_water', False))
        keep_clear = [
            Vec3(*config.PLAYER_STAGE_SPAWN),
            Vec3(*config.BOSS_STAGE_SPAWN),
            Vec3(*config.ESCAPE_DEVICE_POS),
        ] + [self.arena.gate_position(d) for d in GATE_DIRECTIONS]
        self.arena.spawn_obstacles(keep_clear=keep_clear)

        self._reset_escape()
        # 최종 스테이지: 탈출 장치 미배치
        self.arena.set_device_active(n < config.STAGE_COUNT)

        if n >= config.STAGE_COUNT:
            # 최종 스테이지: 목숨 강제 1, 차감분 기록 (재화 전환 보너스 +5%/개)
            self.final_lives_forfeited += max(0, self.lives - config.FINAL_STAGE_LIVES)
            self.lives = config.FINAL_STAGE_LIVES

        # HP는 스테이지 간 유지 (회복은 상점에서). 런 시작/사망 리스폰만 풀회복.
        self.player.reset(Vec3(*config.PLAYER_STAGE_SPAWN),
                          full_heal=(n == 1 or self.player.is_dead))
        self.stage_boss_max_hp = boss_max_hp(n)
        boss = boss_cls(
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
        boss.on_damage_dealt = self.economy.add_damage_gold
        if self.escape_active:
            boss.set_weakened(True)  # 약화 시간 중 분열한 개체도 약화 상태로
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
        # 마지막 보스 처치 = 스테이지 클리어 (탈출 페널티는 적용된 채 유지)
        self.economy.add_kill_bonus(self.stage_boss_max_hp)
        self._finish_stage(f'STAGE {self.stage} CLEAR')

    def _finish_stage(self, banner_text):
        """처치/탈출 공통: 정산 후 상점(다음 스테이지) 또는 런 클리어."""
        self.escape_active = False
        self.arena.close_gate()
        self.economy.settle_stage()
        if self.stage >= config.STAGE_COUNT:
            if self.on_run_clear:
                self.on_run_clear()
        else:
            self._show_banner(banner_text)
            next_stage = self.stage + 1
            self._schedule(lambda: self.on_stage_complete(next_stage),
                           config.STAGE_CLEAR_DELAY)

    # ── 매 프레임 ─────────────────────────────────────────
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
            return

        self._update_escape(time.dt)

    # ── 탈출 시스템 ───────────────────────────────────────
    def _reset_escape(self):
        self.escape_used = False
        self.escape_active = False
        self.escape_charge = 0.0
        self.escape_time_left = 0.0
        self.player_near_device = False
        self.arena.close_gate()

    def _update_escape(self, dt):
        device_ok = (
            self.stage < config.STAGE_COUNT
            and not self.escape_used
            and self.player.enabled
        )
        near = False
        if device_ok:
            to_device = self.player.world_position - self.arena.device_position
            to_device.y = 0
            near = to_device.length() <= config.ESCAPE_DEVICE_RADIUS
            if near and held_keys['e']:
                self.escape_charge += dt
                if self.escape_charge >= config.ESCAPE_HOLD_TIME:
                    self._activate_escape()
            else:
                self.escape_charge = 0.0
        else:
            self.escape_charge = 0.0
        self.player_near_device = near

        if self.escape_active:
            self.escape_time_left -= dt
            to_gate = self.player.world_position - self.gate_world_position
            to_gate.y = 0
            if to_gate.length() <= config.ESCAPE_GATE_RADIUS:
                self._finish_stage('ESCAPED')  # 목숨 유지, 처치 보너스 없음
            elif self.escape_time_left <= 0:
                self._fail_escape()

    def _activate_escape(self):
        self.escape_used = True
        self.escape_active = True
        self.escape_charge = 0.0
        self.escape_time_left = config.ESCAPE_TIME_LIMIT
        self.economy.apply_escape_penalty()  # 작동 순간 확정 — 처치해도 유지
        direction = random.choice(list(GATE_DIRECTIONS))
        self.arena.open_gate(direction)
        for boss in self.bosses:
            boss.set_weakened(True)
        fx.burst(self.arena.device_position + Vec3(0, 1.5, 0), color.cyan,
                 count=10, speed=7)
        fx.play_sound('escape_open')
        self._show_banner(f'ESCAPE GATE OPEN: {direction.upper()}')

    def _fail_escape(self):
        """시간 초과: 탈출구 닫힘 + 보스 원상 복구. 장치는 재사용 불가."""
        self.escape_active = False
        self.arena.close_gate()
        for boss in self.bosses:
            boss.set_weakened(False)
        self._show_banner('GATE CLOSED')

    # ── 사망 ─────────────────────────────────────────────
    def _handle_player_death(self):
        self.player.enabled = False  # 사망 연출: 숨김 + 조작/피격 정지
        self.escape_active = False
        self.arena.close_gate()
        self.economy.apply_death_penalty()
        self.lives -= 1
        self.economy.settle_stage()
        if self.lives <= 0:
            if self.on_game_over:
                self.on_game_over()
        else:
            # 스테이지 1~9 사망: 같은 스테이지 재도전 없이 상점 → 다음 스테이지
            self._show_banner('LIFE -1')
            next_stage = self.stage + 1
            self._schedule(lambda: self.on_stage_complete(next_stage),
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

    @property
    def escape_charge_ratio(self):
        return min(1.0, self.escape_charge / config.ESCAPE_HOLD_TIME)

    @property
    def gate_world_position(self):
        return self.arena.gate_position(self.arena.gate_direction)
