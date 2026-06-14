"""보스 6: 역병 의사 — 디버프 특화형.

기본 ① 독안개 장판 (지속 피해)
기본 ② 느린 유도 독병 투척
후반: 독안개가 플레이어를 추적, 피격/안개에 중독 부여 (받는 피해 증가)
"""

from ursina import Entity, color

import config
import fx
from boss_base import BossBase
from bosses.common import AimedBurst, GroundHazard, MultiStrike


class PlagueDoctor(BossBase):
    boss_name = '역병 의사'
    arena_shape = 'square'
    arena_water = False

    def __init__(self, stage, player, arena, bullet_pool, **kwargs):
        super().__init__(stage, player, arena, bullet_pool, **kwargs)
        self.build_body(config.PLAGUE_RADIUS, color.rgb(0.18, 0.32, 0.2))
        self.move_speed = config.PLAGUE_MOVE_SPEED
        Entity(  # 새부리 가면
            parent=self, model='cube', color=color.rgb(0.85, 0.8, 0.7),
            scale=(0.35, 0.35, 1.2),
            position=(0, config.PLAGUE_RADIUS * 0.4, config.PLAGUE_RADIUS * 0.8),
            rotation_x=15,
        )
        Entity(  # 모자
            parent=self, model='cube', color=color.rgb(0.1, 0.12, 0.1),
            scale=(1.2, 0.25, 1.2), position=(0, config.PLAGUE_RADIUS * 0.95, 0),
        )

        def poison_cloud(boss, point):
            GroundHazard(
                point, config.PLAGUE_CLOUD_RADIUS, config.PLAGUE_CLOUD_DURATION,
                boss.player, color.rgba(0.4, 0.8, 0.25, 0.45),
                dps=config.PLAGUE_CLOUD_DPS,
                poison=boss.late_patterns_enabled,        # 후반: 중독 부여
                chase_speed=(config.PLAGUE_CLOUD_CHASE_SPEED
                             if boss.late_patterns_enabled else 0.0),
                parent=boss.hazard_parent,
            )

        def poison_hit(target):
            fx.play_sound('flask_land')  # 독병이 깨지며 착탄
            if hasattr(target, 'apply_poison') and self.late_patterns_enabled:
                target.apply_poison(config.POISON_DURATION)

        self.register_pattern(MultiStrike(
            'poison_clouds', config.PLAGUE_CLOUD_COUNT, config.PLAGUE_CLOUD_RADIUS,
            0, config.PLAGUE_CLOUD_RECOVERY, config.PLAGUE_CLOUD_SPREAD,
            hazard_factory=poison_cloud, strike_tint=color.rgb(0.4, 0.8, 0.25),
            strike_sound='gas',
        ))
        self.register_pattern(AimedBurst(
            'poison_flask', 1, config.PLAGUE_FLASK_DAMAGE, config.PLAGUE_FLASK_SPEED,
            config.PLAGUE_FLASK_RECOVERY, fan=True,
            bullet_radius=config.PLAGUE_FLASK_BULLET_RADIUS,
            homing_turn=config.PLAGUE_FLASK_TURN_RATE, hit_effect=poison_hit,
            fire_sound='flask_throw',
        ))
