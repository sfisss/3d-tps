"""사격 로직: 좌클릭 홀드 시 자동 연사.

공격력/공격 속도는 RunStats 배율을 반영하고,
산탄(3갈래)·관통탄(아이템) 효과를 적용한다.
"""

import math

from ursina import Entity, Vec3, mouse, time

import config
import fx


class Weapon(Entity):
    def __init__(self, player, camera_rig, bullet_pool, **kwargs):
        super().__init__(**kwargs)
        self.player = player
        self.camera_rig = camera_rig
        self.bullet_pool = bullet_pool
        self._cooldown = 0.0

    @property
    def fire_interval(self):
        return 1.0 / (config.PLAYER_FIRE_RATE * self.player.stats.fire_rate_mult)

    @property
    def damage(self):
        return config.PLAYER_DAMAGE * self.player.stats.damage_mult

    def update(self):
        self._cooldown = max(0.0, self._cooldown - time.dt)
        if not self.player.enabled or self.player.is_dead:
            return
        if mouse.left and self._cooldown <= 0:
            self.fire()
            self._cooldown = self.fire_interval

    def fire(self):
        stats = self.player.stats
        fx.play_sound('shotgun' if stats.triple_shot else 'shoot')
        muzzle = self.player.muzzle_world_position
        direction = self.camera_rig.aim_point() - muzzle
        if direction.length() == 0:
            direction = self.player.forward
        direction = direction.normalized()

        if stats.triple_shot:
            # 산탄: 1발이 3갈래, 각 대미지 60%
            spread = config.TRIPLE_SHOT_SPREAD_DEG
            damage = self.damage * config.TRIPLE_SHOT_DAMAGE_MULT
            for deg in (-spread, 0, spread):
                self.bullet_pool.spawn(
                    muzzle, _rotate_y(direction, deg), damage, pierce=stats.pierce,
                )
        else:
            self.bullet_pool.spawn(muzzle, direction, self.damage, pierce=stats.pierce)


def _rotate_y(v, deg):
    """벡터를 월드 Y축 기준으로 deg도 회전한다 (산탄 퍼짐용)."""
    rad = math.radians(deg)
    cos, sin = math.cos(rad), math.sin(rad)
    return Vec3(v.x * cos + v.z * sin, v.y, -v.x * sin + v.z * cos)
