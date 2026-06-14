"""설정 화면: 마우스 감도 + 채널별 음량(플레이어/적/음악)을 슬라이더로 조절.

값 변경 즉시 save.json에 저장하고 카메라 감도 / fx 음량에 실시간 반영한다.
메인 메뉴와 일시정지에서 [S]로 진입, [ESC]/[ENTER]로 돌아간다.
"""

from ursina import Entity, Slider, Text, camera, color

import config
import fx


class SettingsScreen(Entity):
    def __init__(self, save, camera_rig, **kwargs):
        super().__init__(parent=camera.ui, enabled=False, ignore_paused=True, **kwargs)
        self.save = save
        self.camera_rig = camera_rig

        self.bg = Entity(parent=self, model='quad', scale=(2, 1.2), z=1,
                         color=color.black)
        self.title = Text(parent=self, text='설정', origin=(0, 0),
                          position=(0, 0.38), scale=2)

        # (라벨, y, 최소, 최대, 스텝, 초기값, 채널) — 채널 None이면 감도
        self.sens = self._make('마우스 감도', 0.18, config.SENSITIVITY_MIN,
                               config.SENSITIVITY_MAX, 5, save.sensitivity, None)
        self.vol_player = self._make('플레이어 음량', 0.02, 0, 100, 5,
                                     round(save.volumes['player'] * 100), 'player')
        self.vol_enemy = self._make('적 음량', -0.14, 0, 100, 5,
                                    round(save.volumes['enemy'] * 100), 'enemy')
        self.vol_music = self._make('음악 음량', -0.30, 0, 100, 5,
                                    round(save.volumes['music'] * 100), 'music')

        self.hint = Text(parent=self, text='[ESC] 뒤로', origin=(0, 0),
                         position=(0, -0.42), scale=1)

        # 콜백은 슬라이더 생성/초기값 설정이 끝난 뒤 연결 (초기화 중 오발 방지)
        self.sens.on_value_changed = self._on_sensitivity
        for slider, channel in ((self.vol_player, 'player'),
                                (self.vol_enemy, 'enemy'),
                                (self.vol_music, 'music')):
            slider.on_value_changed = (lambda s=slider, c=channel:
                                       self._on_volume(c, s))

        # 설정은 application.paused 상태에서 열리므로, 슬라이더(드래그 가능 손잡이)가
        # 일시정지 중에도 동작하도록 하위 엔티티 전체에 ignore_paused를 적용한다.
        self._propagate_ignore_paused(self)

    @staticmethod
    def _propagate_ignore_paused(entity):
        entity.ignore_paused = True
        for child in entity.children:
            SettingsScreen._propagate_ignore_paused(child)

    def _make(self, label, y, lo, hi, step, default, channel):
        Text(parent=self, text=label, origin=(1, 0), position=(-0.18, y), scale=1)
        return Slider(min=lo, max=hi, default=default, step=step, dynamic=True,
                      parent=self, x=-0.12, y=y)

    def _on_sensitivity(self):
        self.camera_rig.sensitivity = self.save.set_sensitivity(self.sens.value)

    def _on_volume(self, channel, slider):
        value = slider.value / 100.0
        self.save.set_volume(channel, value)
        fx.set_channel_volume(channel, value)

    def open(self):
        self.enabled = True

    def close(self):
        self.enabled = False
