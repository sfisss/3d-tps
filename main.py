"""진입점 + 게임 상태 머신.

상태: COMBAT(전투), PAUSED(일시정지), GAME_OVER(목숨 소진), RUN_CLEAR(10스테이지 클리어).
이후 작업에서 상점/탈출 등의 상태가 추가된다.
"""

from enum import Enum, auto

from ursina import Ursina, Entity, Text, application, color, mouse, window

import config
from arena import Arena
from bullet_pool import BulletPool
from camera_rig import CameraRig
from player import Player
from stage_manager import StageManager
from ui.hud import HUD
from weapon import Weapon


class GameState(Enum):
    COMBAT = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    RUN_CLEAR = auto()


class Game(Entity):
    def __init__(self, **kwargs):
        super().__init__(ignore_paused=True, **kwargs)
        self.arena = Arena()
        self.player = Player(arena=self.arena, position=config.PLAYER_STAGE_SPAWN)
        self.camera_rig = CameraRig(self.player)
        self.bullet_pool = BulletPool(self.arena)
        self.bullet_pool.register_target(self.player, hit_by='enemy')
        self.weapon = Weapon(self.player, self.camera_rig, self.bullet_pool)
        self.stage_manager = StageManager(
            self.player, self.arena, self.bullet_pool,
            on_game_over=lambda: self.set_state(GameState.GAME_OVER),
            on_run_clear=lambda: self.set_state(GameState.RUN_CLEAR),
        )
        self.hud = HUD(self.player, self.stage_manager)

        # 게임 내 텍스트는 ASCII만 사용 (ursina 기본 폰트가 한글 미지원)
        self.pause_overlay = Text(
            'PAUSED\n(ESC: RESUME)',
            origin=(0, 0),
            scale=2,
            color=color.white,
            background=True,
            enabled=False,
            ignore_paused=True,
        )
        self.end_overlay = Text(
            '',
            origin=(0, 0),
            scale=2,
            color=color.white,
            background=True,
            enabled=False,
            ignore_paused=True,
        )

        self.state = GameState.COMBAT
        self._enter_combat()
        self.stage_manager.start_run()

    def input(self, key):
        if key == 'escape':
            if self.state == GameState.COMBAT:
                self.set_state(GameState.PAUSED)
            elif self.state == GameState.PAUSED:
                self.set_state(GameState.COMBAT)
        elif key == 'enter' and self.state in (GameState.GAME_OVER, GameState.RUN_CLEAR):
            self.stage_manager.start_run()
            self.set_state(GameState.COMBAT)

    def set_state(self, state):
        self.state = state
        if state == GameState.COMBAT:
            self._enter_combat()
        elif state == GameState.PAUSED:
            self._enter_paused()
        elif state == GameState.GAME_OVER:
            self._enter_end_screen('GAME OVER\n(ENTER: NEW RUN)')
        elif state == GameState.RUN_CLEAR:
            self._enter_end_screen(
                f'CLEAR!\nALL {config.STAGE_COUNT} STAGES COMPLETE\n(ENTER: NEW RUN)'
            )

    def _enter_combat(self):
        application.paused = False
        self._set_mouse(locked=True)
        self.pause_overlay.enabled = False
        self.end_overlay.enabled = False

    def _enter_paused(self):
        application.paused = True
        self._set_mouse(locked=False)
        self.pause_overlay.enabled = True

    def _enter_end_screen(self, message):
        application.paused = True
        self._set_mouse(locked=False)
        self.end_overlay.text = message
        self.end_overlay.enabled = True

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
