"""진입점 + 게임 상태 머신.

현재 상태: COMBAT(전투), PAUSED(일시정지)만 존재.
이후 작업에서 상점/스테이지 전환 등의 상태가 추가된다.
"""

from enum import Enum, auto

from ursina import Ursina, Entity, Text, application, color, mouse, window

import config
from arena import Arena
from bullet_pool import BulletPool
from camera_rig import CameraRig
from player import Player
from ui.hud import HUD
from weapon import Weapon


class GameState(Enum):
    COMBAT = auto()
    PAUSED = auto()


class Game(Entity):
    def __init__(self, **kwargs):
        super().__init__(ignore_paused=True, **kwargs)
        self.arena = Arena()
        self.player = Player(arena=self.arena, position=(0, 0, 0))
        self.camera_rig = CameraRig(self.player)
        self.bullet_pool = BulletPool(self.arena)
        self.weapon = Weapon(self.player, self.camera_rig, self.bullet_pool)
        self.hud = HUD(self.player)

        self.pause_overlay = Text(
            'PAUSED\n(ESC: 재개)',
            origin=(0, 0),
            scale=2,
            color=color.white,
            background=True,
            enabled=False,
            ignore_paused=True,
        )

        self.state = GameState.COMBAT
        self._enter_combat()

    def input(self, key):
        if key == 'escape':
            if self.state == GameState.COMBAT:
                self.set_state(GameState.PAUSED)
            elif self.state == GameState.PAUSED:
                self.set_state(GameState.COMBAT)

    def set_state(self, state):
        self.state = state
        if state == GameState.COMBAT:
            self._enter_combat()
        elif state == GameState.PAUSED:
            self._enter_paused()

    def _enter_combat(self):
        application.paused = False
        self._set_mouse(locked=True)
        self.pause_overlay.enabled = False

    def _enter_paused(self):
        application.paused = True
        self._set_mouse(locked=False)
        self.pause_overlay.enabled = True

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
