"""보스 2: 화염 기사 — 검을 휘두르는 근접 돌진형.

기본 ① 직선 돌진 (경로 예고 → 고속 돌진, 접촉 피해)
기본 ② 부채꼴 참격파 (투사체 일제 발사)
후반: 3연속 돌진 + 돌진 경로에 화염 장판
"""

from ursina import Entity, color

import config
from boss_base import BossBase
from bosses.common import AimedBurst, ChargeAttack, GroundHazard


def _flame_trail(boss, point):
    GroundHazard(
        point, config.FLAME_TRAIL_RADIUS, config.FLAME_TRAIL_DURATION,
        boss.player, color.rgba(1.0, 0.45, 0.1, 0.5),
        dps=config.FLAME_TRAIL_DPS, parent=boss.hazard_parent,
    )


class FlameKnight(BossBase):
    boss_name = '화염 기사'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.FLAME_RADIUS, color.rgb(0.85, 0.3, 0.15))
        self.move_speed = config.FLAME_MOVE_SPEED
        Entity(  # 투구 장식
            parent=self, model='cube', color=color.rgb(0.4, 0.12, 0.08),
            scale=(0.9, 0.5, 0.9), position=(0, config.FLAME_RADIUS * 0.8, 0),
        )
        Entity(  # 대검
            parent=self, model='cube', color=color.rgb(1.0, 0.6, 0.2), unlit=True,
            scale=(0.18, 0.18, 2.4), position=(config.FLAME_RADIUS * 0.8, 0, 0.8),
        )

        self.register_pattern(ChargeAttack(
            'charge', config.FLAME_CHARGE_DAMAGE, config.FLAME_CHARGE_SPEED,
            config.FLAME_CHARGE_RANGE, config.FLAME_CHARGE_WIDTH,
            config.FLAME_CHARGE_RECOVERY,
        ))
        self.register_pattern(AimedBurst(
            'slash_wave', config.FLAME_SLASH_COUNT, config.FLAME_SLASH_DAMAGE,
            config.FLAME_SLASH_SPEED, config.FLAME_SLASH_RECOVERY,
            spread=config.FLAME_SLASH_SPREAD, fan=True, fire_sound='slash',
        ))
        self.register_pattern(ChargeAttack(
            'triple_charge', config.FLAME_CHARGE_DAMAGE, config.FLAME_CHARGE_SPEED,
            config.FLAME_CHARGE_RANGE, config.FLAME_CHARGE_WIDTH,
            config.FLAME_CHARGE_RECOVERY,
            repeats=config.FLAME_TRIPLE_CHARGES,
            trail_factory=_flame_trail, trail_spacing=config.FLAME_TRAIL_SPACING,
            late_only=True,
        ))
