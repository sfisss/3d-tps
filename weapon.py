"""사격 로직: 좌클릭 홀드 시 자동 연사 (초당 PLAYER_FIRE_RATE발)."""

from ursina import Entity, mouse, time

import config


class Weapon(Entity):
    def __init__(self, player, camera_rig, bullet_pool, **kwargs):
        super().__init__(**kwargs)
        self.player = player
        self.camera_rig = camera_rig
        self.bullet_pool = bullet_pool
        self.fire_interval = 1.0 / config.PLAYER_FIRE_RATE
        self._cooldown = 0.0

    def update(self):
        self._cooldown = max(0.0, self._cooldown - time.dt)
        if not self.player.enabled or self.player.is_dead:
            return
        if mouse.left and self._cooldown <= 0:
            self.fire()
            self._cooldown = self.fire_interval

    def fire(self):
        muzzle = self.player.muzzle_world_position
        direction = self.camera_rig.aim_point() - muzzle
        if direction.length() == 0:
            direction = self.player.forward
        self.bullet_pool.spawn(muzzle, direction.normalized(), config.PLAYER_DAMAGE)
