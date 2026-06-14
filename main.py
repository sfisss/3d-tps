"""진입점 + 게임 상태 머신.

상태 흐름:
  MENU → (ENTER) COMBAT ↔ PAUSED(→ M: 메인 메뉴) / (T) TUTORIAL / (Q) 종료
  COMBAT → 스테이지 종료(처치/탈출/사망) → SHOP → (ENTER) 다음 스테이지
  COMBAT → 목숨 0 → GAME_OVER(정산) → (ENTER) PERM_SHOP → (ENTER) MENU
  COMBAT → 스테이지 10 처치 → RUN_CLEAR(정산) → (ENTER) PERM_SHOP → (ENTER) MENU
"""

import os
import random
import sys
from enum import Enum, auto
from pathlib import Path

from ursina import Ursina, Entity, Text, application, camera, color, mouse, window

import config
import fx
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
from ui.settings import SettingsScreen
from weapon import Weapon


class GameState(Enum):
    MENU = auto()
    TUTORIAL = auto()
    SETTINGS = auto()
    COMBAT = auto()
    PAUSED = auto()
    SHOP = auto()
    GAME_OVER = auto()
    RUN_CLEAR = auto()
    PERM_SHOP = auto()


TUTORIAL_TEXT = """튜토리얼

조작
  WASD: 이동   마우스: 조준   좌클릭: 사격   우클릭: 줌
  SHIFT: 대시   V: 어깨 전환   ESC: 일시정지

규칙
  - 10개 스테이지. 보스 순서는 매 런 무작위로 섞인다.
  - 보스를 처치하면 스테이지 클리어 (처치 보너스 골드),
    또는 탈출: 보스마다 발광하는 탈출 목표가 있다 (좌상단 표시).
    완료하면 녹색 탈출구가 열리고 20초 안에 도달해야 한다.
    탈출하면 목숨을 지키고, 개방 순간 스테이지 골드 x1.1 보너스
    + 보유 골드 x1.1. 스테이지당 1회.
  - 사망하면 목숨 1을 잃고 스테이지 골드가 절반(x0.5)이 되며,
    다음 스테이지로 넘어간다.
  - 매 스테이지 후 상점이 열린다. 아이템은 런 내내 유지된다.
  - 보스 공격력은 스테이지마다 1.1배씩 강해진다.
  - !! 최종 스테이지(10): 탈출 불가 - 보스를 반드시 처치해야 하고,
    진입 시 목숨이 1로 고정된다. !!
  - 런 종료 시 보유 골드(+상점 사용 골드의 50%)가
    영구 강화용 특수 재화로 전환된다.

[ENTER] 메뉴로"""


class Game(Entity):
    def __init__(self, save_path=None, **kwargs):
        super().__init__(ignore_paused=True, **kwargs)
        self.save = SaveSystem(save_path)
        for channel, volume in self.save.volumes.items():  # 저장된 음량 적용
            fx.set_channel_volume(channel, volume)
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
        self.settings = SettingsScreen(self.save, self.camera_rig)
        self._pending_stage = None
        self._settings_return = GameState.MENU   # 설정 진입 전 화면 (복귀용)
        self._combat_track = config.BGM_COMBAT_TRACKS[0]  # 런마다 new_run에서 교체

        # 메인 메뉴 / 정산(엔딩·게임오버) 화면 검정 배경 (텍스트 뒤 전체 화면)
        self.fullscreen_bg = Entity(
            parent=camera.ui, model='quad', scale=(2, 1.2), color=color.black,
            z=0.9, enabled=False, ignore_paused=True,
        )

        # 게임 내 텍스트는 NanumGothic 폰트로 한글 표시 (main()에서 기본 폰트 설정)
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
        self._combat_track = random.choice(config.BGM_COMBAT_TRACKS)  # 런 전투 BGM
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
            elif self.state == GameState.SETTINGS:
                self.set_state(self._settings_return)  # 설정 → 진입 전 화면
        elif key == 'enter':
            if self.state == GameState.MENU:
                self.new_run()
            elif self.state == GameState.TUTORIAL:
                self.set_state(GameState.MENU)
            elif self.state == GameState.SETTINGS:
                self.set_state(self._settings_return)
            elif self.state == GameState.SHOP:
                self._leave_shop()
            elif self.state in (GameState.GAME_OVER, GameState.RUN_CLEAR):
                self.set_state(GameState.PERM_SHOP)
            elif self.state == GameState.PERM_SHOP:
                self.set_state(GameState.MENU)
        elif self.state == GameState.MENU:
            if key == 'p':
                self.set_state(GameState.PERM_SHOP)
            elif key == 's':
                self._open_settings()
            elif key == 't':
                self.set_state(GameState.TUTORIAL)
            elif key == 'q':
                application.quit()
        elif self.state == GameState.COMBAT:
            # 디버그 치트: O = 골드 +100, P = 현재 스테이지 즉시 클리어 판정
            if key == 'o':
                self.economy.gold += 100
            elif key == 'p':
                for boss in list(self.stage_manager.bosses):
                    boss.take_damage(boss.hp)
        elif self.state == GameState.PAUSED:
            if key == 'm':
                self.set_state(GameState.MENU)  # 런 포기 → 메인 메뉴
            elif key == 's':
                self._open_settings()

    def _open_settings(self):
        self._settings_return = self.state   # 메뉴/일시정지에서 진입 → 복귀 지점 기억
        self.set_state(GameState.SETTINGS)

    def set_state(self, state):
        self.state = state
        self._hide_screens()
        in_combat = state in (GameState.COMBAT, GameState.PAUSED)
        self.hud.enabled = in_combat
        application.paused = state != GameState.COMBAT
        self._set_mouse(locked=state == GameState.COMBAT)

        if state == GameState.MENU:
            self.menu_overlay.text = (
                'Boss Rush: Escape\n'
                f'특수 재화: {self.save.special}\n\n'
                '[ENTER] 게임 시작\n'
                '[P] 영구 강화\n'
                '[S] 설정\n'
                '[T] 튜토리얼\n'
                '[Q] 종료'
            )
            self.menu_overlay.enabled = True
            self.fullscreen_bg.enabled = True   # 검정 배경
            fx.play_bgm(config.BGM_MENU_TRACK)
        elif state == GameState.COMBAT:
            # 전투 BGM은 스테이지가 바뀌어도 유지된다 (같은 트랙이면 재시작 안 함)
            fx.play_bgm(self._combat_track)
        elif state == GameState.TUTORIAL:
            self.tutorial_overlay.enabled = True
        elif state == GameState.SETTINGS:
            self.fullscreen_bg.enabled = True   # 검정 배경
            self.settings.open()
        elif state == GameState.PAUSED:
            self._refresh_pause_overlay()
            self.pause_overlay.enabled = True
            fx.play_sound('pause')
        elif state == GameState.SHOP:
            self.shop.open(self.stage_manager.stage)
        elif state == GameState.PERM_SHOP:
            self.perm_shop.open()
        elif state in (GameState.GAME_OVER, GameState.RUN_CLEAR):
            self.fullscreen_bg.enabled = True   # 검정 배경 (엔딩/게임오버)
            fx.stop_bgm()
            if state == GameState.RUN_CLEAR:
                fx.play_sound('run_clear')  # 클리어 팡파레
            self._settle_run(cleared=state == GameState.RUN_CLEAR)

    def _refresh_pause_overlay(self):
        self.pause_overlay.text = (
            '일시정지\n\n'
            '[ESC] 계속하기\n'
            '[S] 설정\n'
            '[M] 메인 메뉴'
        )

    def _hide_screens(self):
        self.fullscreen_bg.enabled = False
        self.menu_overlay.enabled = False
        self.pause_overlay.enabled = False
        self.settle_overlay.enabled = False
        self.tutorial_overlay.enabled = False
        self.settings.close()
        self.shop.close()
        self.perm_shop.close()

    # ── 런 종료 정산: 골드 → 특수 재화 ─────────────────────
    def _settle_run(self, cleared):
        stage = self.stage_manager.stage
        special, rate = self.economy.convert_to_special(stage, cleared)
        self.save.add_special(special)
        lines = ['게임 클리어!' if cleared else '게임 오버', '']
        lines.append(f'도달 스테이지: {stage}/{config.STAGE_COUNT}')
        lines.append(f'보유 골드: {self.economy.gold}')
        if self.economy.spent:
            lines.append(f'사용 골드: {self.economy.spent}'
                         f' ({config.SPENT_GOLD_CONVERT_RATIO * 100:.0f}% 반영)')
        if cleared:
            lines.append(f'클리어 보너스: x{config.CLEAR_GOLD_BONUS}')
        lines.append(f'전환 배율 x{rate:.1f} (도달 스테이지 {stage} x 10%)')
        lines.append(f'특수 재화 +{special}  (총 {self.save.special})')
        lines.append('')
        lines.append('[ENTER] 영구 강화')
        self.settle_overlay.text = '\n'.join(lines)
        self.settle_overlay.enabled = True

    @staticmethod
    def _set_mouse(locked):
        if application.base.win is None:  # 헤드리스(테스트) 환경
            return
        mouse.locked = locked
        mouse.visible = not locked


def main():
    # PyInstaller 번들: 작업 폴더를 추출 폴더(_MEIPASS)로 옮겨
    # 상대경로 에셋(game_sound/, assets/fonts/)을 그대로 찾게 한다.
    if getattr(sys, 'frozen', False):
        os.chdir(sys._MEIPASS)
    app = Ursina(title='3D TPS Boss Rush', development_mode=False)
    # ursina는 asset_folder를 exe 위치 기준으로 잡아 번들 내부 에셋을 못 찾는다.
    # 추출 폴더(_MEIPASS)로 바로잡아야 game_sound/ 음원과 폰트를 검색한다.
    if getattr(sys, 'frozen', False):
        application.asset_folder = Path(sys._MEIPASS)
    Text.default_font = config.UI_FONT   # 한글 표시용 기본 폰트
    window.color = color.rgb(0.05, 0.06, 0.1)
    window.fps_counter.enabled = True
    Game()
    app.run()


if __name__ == '__main__':
    main()
