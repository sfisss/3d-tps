"""진입점 + 게임 상태 머신.

상태 흐름:
  MENU → (ENTER) COMBAT ↔ PAUSED(→ M: 메인 메뉴) / (T) TUTORIAL / (Q) 종료
  COMBAT → 스테이지 종료(처치/탈출/사망) → SHOP → (ENTER) 다음 스테이지
  COMBAT → 목숨 0 → GAME_OVER(정산) → (ENTER) PERM_SHOP → (ENTER) MENU
  COMBAT → 스테이지 10 처치 → RUN_CLEAR(정산) → (ENTER) PERM_SHOP → (ENTER) MENU
"""

from enum import Enum, auto

from ursina import Ursina, Entity, Text, application, color, mouse, window

import config
from arena import Arena
from bullet_pool import BulletPool
from camera_rig import CameraRig
from economy import Economy
from player import Player
from run_stats import RunStats
from save_system import SaveSystem
from shop import PermShop, Shop
from stage_manager import StageManager
from ui.hud import HUD
from weapon import Weapon


class GameState(Enum):
    MENU = auto()
    TUTORIAL = auto()
    COMBAT = auto()
    PAUSED = auto()
    SHOP = auto()
    GAME_OVER = auto()
    RUN_CLEAR = auto()
    PERM_SHOP = auto()


TUTORIAL_TEXT = """TUTORIAL

CONTROLS
  WASD: MOVE   MOUSE: AIM   LMB: FIRE   RMB: ZOOM
  SHIFT: DASH   V: SWAP SHOULDER   ESC: PAUSE
  E: HOLD 3s ON THE DEVICE TO ACTIVATE ESCAPE

RULES
  - 10 STAGES. BOSS ORDER IS SHUFFLED EVERY RUN.
  - KILL THE BOSS TO CLEAR A STAGE (+KILL BONUS GOLD),
    OR ESCAPE: ACTIVATE THE DEVICE, THEN REACH THE GREEN
    GATE WITHIN 20s. ESCAPING KEEPS YOUR LIFE BUT THE
    STAGE GOLD IS REDUCED (x0.8). ONCE PER STAGE.
  - DEATH COSTS 1 LIFE AND HALVES STAGE GOLD (x0.5),
    THEN YOU MOVE ON TO THE NEXT STAGE.
  - HP CARRIES OVER BETWEEN STAGES - HEAL AT THE SHOP.
  - A SHOP OPENS AFTER EVERY STAGE. ITEMS LAST THE RUN.
  - !! FINAL STAGE (10): ESCAPE IS DISABLED - THE BOSS
    MUST BE KILLED, AND YOUR LIVES ARE FORCED TO 1
    WHEN YOU ENTER. !!
  - AT RUN END, HELD GOLD (+50% OF GOLD SPENT IN SHOP)
    CONVERTS TO SPECIAL CURRENCY FOR PERMANENT UPGRADES.

[ENTER] BACK TO MENU"""


class Game(Entity):
    def __init__(self, save_path=None, **kwargs):
        super().__init__(ignore_paused=True, **kwargs)
        self.save = SaveSystem(save_path)
        self.stats = RunStats(self.save)
        self.economy = Economy()

        self.arena = Arena()
        self.player = Player(arena=self.arena, stats=self.stats,
                             position=config.PLAYER_STAGE_SPAWN)
        self.camera_rig = CameraRig(self.player)
        self.camera_rig.sensitivity = self.save.sensitivity
        self.bullet_pool = BulletPool(self.arena)
        self.bullet_pool.register_target(self.player, hit_by='enemy')
        self.weapon = Weapon(self.player, self.camera_rig, self.bullet_pool)
        self.stage_manager = StageManager(
            self.player, self.arena, self.bullet_pool, self.economy,
            on_stage_complete=self._on_stage_complete,
            on_game_over=lambda: self.set_state(GameState.GAME_OVER),
            on_run_clear=lambda: self.set_state(GameState.RUN_CLEAR),
        )
        self.hud = HUD(self.player, self.stage_manager, self.economy)
        self.shop = Shop(self.economy, self.stats, self.player)
        self.perm_shop = PermShop(self.save)
        self._pending_stage = None

        # 게임 내 텍스트는 ASCII만 사용 (ursina 기본 폰트가 한글 미지원)
        overlay_kwargs = dict(origin=(0, 0), scale=2, color=color.white,
                              background=True, enabled=False, ignore_paused=True)
        self.menu_overlay = Text('', **overlay_kwargs)
        self.pause_overlay = Text('', **overlay_kwargs)
        self.settle_overlay = Text('', **overlay_kwargs)
        self.settle_overlay.scale = 1.4
        self.tutorial_overlay = Text(TUTORIAL_TEXT, **overlay_kwargs)
        self.tutorial_overlay.scale = 1.0

        self.state = GameState.MENU
        self.set_state(GameState.MENU)

    # ── 런 시작 ───────────────────────────────────────────
    def new_run(self):
        """새 런: 영구 업그레이드 기반값으로 능력치/경제/스테이지 초기화."""
        self.stats.reset_run(self.save)
        self.economy.start_run(seed_gold=self.save.seed_gold)
        self.stage_manager.start_run(lives=self.save.run_lives)
        self.set_state(GameState.COMBAT)

    def _on_stage_complete(self, next_stage):
        """스테이지 종료(처치/탈출/사망 공통) → 상점."""
        self._pending_stage = next_stage
        self.set_state(GameState.SHOP)

    def _leave_shop(self):
        self.stage_manager.start_stage(self._pending_stage)
        self.set_state(GameState.COMBAT)

    # ── 입력 / 상태 전환 ──────────────────────────────────
    def input(self, key):
        if key == 'escape':
            if self.state == GameState.COMBAT:
                self.set_state(GameState.PAUSED)
            elif self.state == GameState.PAUSED:
                self.set_state(GameState.COMBAT)
            elif self.state == GameState.TUTORIAL:
                self.set_state(GameState.MENU)
        elif key == 'enter':
            if self.state == GameState.MENU:
                self.new_run()
            elif self.state == GameState.TUTORIAL:
                self.set_state(GameState.MENU)
            elif self.state == GameState.SHOP:
                self._leave_shop()
            elif self.state in (GameState.GAME_OVER, GameState.RUN_CLEAR):
                self.set_state(GameState.PERM_SHOP)
            elif self.state == GameState.PERM_SHOP:
                self.set_state(GameState.MENU)
        elif self.state == GameState.MENU:
            if key == 'p':
                self.set_state(GameState.PERM_SHOP)
            elif key == 't':
                self.set_state(GameState.TUTORIAL)
            elif key == 'q':
                application.quit()
        elif self.state == GameState.PAUSED:
            if key == 'm':
                self.set_state(GameState.MENU)  # 런 포기 → 메인 메뉴
            elif key in ('left arrow', 'right arrow'):
                step = (config.SENSITIVITY_STEP if key == 'right arrow'
                        else -config.SENSITIVITY_STEP)
                self.camera_rig.sensitivity = self.save.set_sensitivity(
                    self.save.sensitivity + step)
                self._refresh_pause_overlay()

    def set_state(self, state):
        self.state = state
        self._hide_screens()
        in_combat = state in (GameState.COMBAT, GameState.PAUSED)
        self.hud.enabled = in_combat
        application.paused = state != GameState.COMBAT
        self._set_mouse(locked=state == GameState.COMBAT)

        if state == GameState.MENU:
            self.menu_overlay.text = (
                '3D TPS BOSS RUSH\n'
                f'SPECIAL: {self.save.special}\n\n'
                '[ENTER] START RUN\n'
                '[P] PERMANENT UPGRADES\n'
                '[T] TUTORIAL\n'
                '[Q] QUIT'
            )
            self.menu_overlay.enabled = True
        elif state == GameState.TUTORIAL:
            self.tutorial_overlay.enabled = True
        elif state == GameState.PAUSED:
            self._refresh_pause_overlay()
            self.pause_overlay.enabled = True
        elif state == GameState.SHOP:
            self.shop.open()
        elif state == GameState.PERM_SHOP:
            self.perm_shop.open()
        elif state in (GameState.GAME_OVER, GameState.RUN_CLEAR):
            self._settle_run(cleared=state == GameState.RUN_CLEAR)

    def _refresh_pause_overlay(self):
        self.pause_overlay.text = (
            'PAUSED\n\n'
            f'MOUSE SENSITIVITY: {self.save.sensitivity}  [LEFT/RIGHT ARROW]\n\n'
            '[ESC] RESUME\n[M] MAIN MENU'
        )

    def _hide_screens(self):
        self.menu_overlay.enabled = False
        self.pause_overlay.enabled = False
        self.settle_overlay.enabled = False
        self.tutorial_overlay.enabled = False
        self.shop.close()
        self.perm_shop.close()

    # ── 런 종료 정산: 골드 → 특수 재화 ─────────────────────
    def _settle_run(self, cleared):
        forfeited = self.stage_manager.final_lives_forfeited
        special, rate = self.economy.convert_to_special(forfeited, cleared)
        self.save.add_special(special)
        lines = ['RUN CLEAR!' if cleared else 'GAME OVER', '']
        lines.append(f'REACHED STAGE: {self.stage_manager.stage}/{config.STAGE_COUNT}')
        lines.append(f'GOLD HELD: {self.economy.gold}')
        if self.economy.spent:
            lines.append(f'GOLD SPENT: {self.economy.spent}'
                         f' ({config.SPENT_GOLD_CONVERT_RATIO * 100:.0f}% COUNTED)')
        if cleared:
            lines.append(f'CLEAR BONUS: x{config.CLEAR_GOLD_BONUS}')
        lines.append(
            f'CONVERT {rate * 100:.0f}%'
            f' (BASE {config.SPECIAL_BASE_RATE * 100:.0f}%'
            f' + LIVES {forfeited} x {config.SPECIAL_RATE_PER_FORFEITED_LIFE * 100:.0f}%)'
        )
        lines.append(f'SPECIAL +{special}  (TOTAL {self.save.special})')
        lines.append('')
        lines.append('[ENTER] PERMANENT UPGRADES')
        self.settle_overlay.text = '\n'.join(lines)
        self.settle_overlay.enabled = True

    @staticmethod
    def _set_mouse(locked):
        if application.base.win is None:  # 헤드리스(테스트) 환경
            return
        mouse.locked = locked
        mouse.visible = not locked


def main():
    app = Ursina(title='3D TPS Boss Rush', development_mode=False)
    window.color = color.rgb(0.05, 0.06, 0.1)
    window.fps_counter.enabled = True
    Game()
    app.run()


if __name__ == '__main__':
    main()
