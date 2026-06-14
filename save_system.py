"""영구 업그레이드 + 저장 (save.json).

특수 재화 보유량과 영구 업그레이드 레벨을 JSON 1파일에 저장하고,
게임 시작 시 로드해 새 런에 적용한다. 업그레이드 정의는
config.PERM_UPGRADES (데이터 주도).
"""

import json
import os

import config


class SaveSystem:
    def __init__(self, path=None):
        self.path = path or config.SAVE_PATH
        self.special = 0
        self.upgrades = {u['id']: 0 for u in config.PERM_UPGRADES}
        self.sensitivity = config.MOUSE_SENSITIVITY
        # 채널별 음량 (0~1): 플레이어 효과음 / 적 효과음 / 음악
        self.volumes = {'player': 1.0, 'enemy': 1.0, 'music': 1.0}
        self.load()

    # ── 저장 / 로드 ───────────────────────────────────────
    def load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, encoding='utf-8') as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            return  # 손상된 저장 파일은 무시하고 새로 시작
        self.special = int(data.get('special', 0))
        self.sensitivity = int(data.get('sensitivity', config.MOUSE_SENSITIVITY))
        for ch, vol in data.get('volumes', {}).items():
            if ch in self.volumes:
                self.volumes[ch] = max(0.0, min(1.0, float(vol)))
        for uid, level in data.get('upgrades', {}).items():
            if uid in self.upgrades:
                self.upgrades[uid] = int(level)

    def save(self):
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump({'special': self.special, 'upgrades': self.upgrades,
                       'sensitivity': self.sensitivity, 'volumes': self.volumes},
                      f, indent=2)

    # ── 설정 ─────────────────────────────────────────────
    def set_sensitivity(self, value):
        self.sensitivity = max(config.SENSITIVITY_MIN,
                               min(config.SENSITIVITY_MAX, int(value)))
        self.save()
        return self.sensitivity

    def set_volume(self, channel, value):
        """채널 음량(0~1) 설정 후 저장."""
        if channel in self.volumes:
            self.volumes[channel] = max(0.0, min(1.0, float(value)))
            self.save()
        return self.volumes.get(channel, 1.0)

    # ── 업그레이드 ────────────────────────────────────────
    @staticmethod
    def upgrade_def(uid):
        return next(u for u in config.PERM_UPGRADES if u['id'] == uid)

    def level(self, uid):
        return self.upgrades[uid]

    def price(self, uid):
        """다음 레벨 가격: 기본가 × 배율^현재레벨 (내림)."""
        upgrade = self.upgrade_def(uid)
        return int(upgrade['base_price'] * upgrade['price_mult'] ** self.level(uid))

    def is_maxed(self, uid):
        max_level = self.upgrade_def(uid)['max_level']
        return max_level is not None and self.level(uid) >= max_level

    def buy(self, uid):
        if self.is_maxed(uid):
            return False
        cost = self.price(uid)
        if self.special < cost:
            return False
        self.special -= cost
        self.upgrades[uid] += 1
        self.save()
        return True

    def add_special(self, amount):
        self.special += amount
        self.save()

    # ── 새 런 적용값 ──────────────────────────────────────
    @property
    def run_lives(self):
        return config.RUN_LIVES + self.level('life') * config.PERM_EXTRA_LIVES

    @property
    def seed_gold(self):
        return self.level('seed') * config.PERM_SEED_GOLD
