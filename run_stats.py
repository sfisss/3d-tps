"""런 한정 플레이어 능력치 (영구 업그레이드 기반값 + 상점 아이템 효과 합산).

상점 구매 효과는 런 동안 유지된다 — 단일 사망으로는 잃지 않으며,
런 종료(게임 오버/클리어) 후 새 런에서 reset_run()으로
영구 업그레이드 기반값부터 다시 시작한다.
"""

import config


class RunStats:
    def __init__(self, save=None):
        self.reset_run(save)

    def reset_run(self, save=None):
        atk_level = save.level('atk') if save else 0
        hp_level = save.level('hp') if save else 0
        self.damage_mult = 1.0 + atk_level * config.PERM_ATK_PER_LEVEL
        self.fire_rate_mult = 1.0
        self.bonus_max_hp = hp_level * config.PERM_HP_PER_LEVEL
        self.move_speed_mult = 1.0
        self.dash_roll = False      # 구르기 교본: 대시 → 구르기
        self.pierce = False         # 관통탄
        self.triple_shot = False    # 산탄
