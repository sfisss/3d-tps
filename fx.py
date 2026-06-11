"""간단한 시각 이펙트 + 사운드 훅.

- burst(): 작은 파편이 퍼지며 사라지는 범용 이펙트 (피격/처치/대시/탈출).
- play_sound(): assets/sfx/<name>.wav 가 있으면 재생, 없으면 무시 (훅만 유지).
"""

import math
import os
import random

from ursina import Audio, Entity, Vec3, color, destroy, time

_SFX_DIR = os.path.join('assets', 'sfx')
_sound_cache = {}


def play_sound(name):
    """사운드 훅: 파일이 있으면 재생, 없으면 no-op."""
    if name not in _sound_cache:
        path = os.path.join(_SFX_DIR, f'{name}.wav')
        try:
            _sound_cache[name] = Audio(path, autoplay=False) if os.path.exists(path) else None
        except Exception:
            _sound_cache[name] = None
    sound = _sound_cache[name]
    if sound:
        sound.play()


class _Particle(Entity):
    def __init__(self, position, direction, speed, lifetime, **kwargs):
        super().__init__(position=position, unlit=True, **kwargs)
        self.direction = direction
        self.speed = speed
        self.life = lifetime
        self.lifetime = lifetime

    def update(self):
        self.life -= time.dt
        if self.life <= 0:
            destroy(self)
            return
        self.position += self.direction * self.speed * time.dt
        self.alpha = max(0.0, self.life / self.lifetime)


def burst(position, tint=color.white, count=8, speed=8, size=0.15, lifetime=0.35):
    """position에서 사방으로 퍼지는 파편 이펙트."""
    for _ in range(count):
        yaw = random.uniform(0, 2 * math.pi)
        pitch = random.uniform(-0.6, 1.0)
        direction = Vec3(math.cos(yaw), pitch, math.sin(yaw)).normalized()
        _Particle(
            Vec3(position), direction, speed * random.uniform(0.5, 1.0), lifetime,
            model='sphere', color=tint, scale=size * random.uniform(0.6, 1.2),
        )
