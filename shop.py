"""런 내 상점 (발라트로 방식) + 영구 업그레이드 상점 UI.

- 매 스테이지 종료 후(처치/탈출/사망 모두) 등장. 슬롯 3개 랜덤 + 리롤.
- 아이템 정의는 config.SHOP_ITEMS (데이터 주도) — apply_item()이 효과를 해석한다.
- 조작: [1~3] 구매, [R] 리롤, [ENTER] 다음 스테이지 (ENTER는 main.Game이 처리).
"""

import random

from ursina import Entity, Text, camera, color

import config
import fx


def apply_item(item, stats, player):
    """아이템 효과 해석기. effect['type']별로 RunStats/플레이어에 적용한다."""
    effect = item['effect']
    kind = effect['type']
    if kind == 'mult':
        setattr(stats, effect['stat'], getattr(stats, effect['stat']) * effect['value'])
    elif kind == 'flag':
        setattr(stats, effect['stat'], True)
    elif kind == 'max_hp':
        stats.bonus_max_hp += effect['value']
        player.heal(effect['value'])  # 즉시 그만큼 회복
    elif kind == 'pierce':
        stats.pierce = True
        stats.damage_mult *= config.PIERCE_DAMAGE_BONUS
    else:
        raise ValueError(f'알 수 없는 아이템 효과: {kind}')


def item_pool(stats):
    """이미 보유한 단일(unique) 아이템을 제외한 구매 후보 목록."""
    pool = []
    for item in config.SHOP_ITEMS:
        if item['unique']:
            effect = item['effect']
            flag = effect['stat'] if effect['type'] == 'flag' else 'pierce'
            if getattr(stats, flag):
                continue
        pool.append(item)
    return pool


class _Screen(Entity):
    """일시정지 중에도 동작하는 전체 화면 UI 베이스 (어둡게 깔리는 패널 포함)."""

    def __init__(self, **kwargs):
        super().__init__(parent=camera.ui, enabled=False, ignore_paused=True, **kwargs)
        self.dim = Entity(
            parent=self, model='quad', scale=(2, 1.2), z=1,
            color=color.rgba(0, 0, 0, 0.8),
        )


class Shop(_Screen):
    def __init__(self, economy, stats, player, **kwargs):
        super().__init__(**kwargs)
        self.economy = economy
        self.stats = stats
        self.player = player
        self.offers = [None] * config.SHOP_SLOTS
        self.price_mult = 1.0   # open(stage)에서 스테이지별 배수로 갱신

        self.title = Text(parent=self, text='상점', origin=(0, 0), position=(0, 0.34), scale=2)
        self.gold_label = Text(parent=self, text='', origin=(0, 0), position=(0, 0.27), scale=1.2)
        self.slot_labels = [
            Text(parent=self, text='', origin=(-0.5, 0), position=(-0.35, 0.15 - i * 0.13), scale=1.0)
            for i in range(config.SHOP_SLOTS)
        ]
        self.footer = Text(
            parent=self,
            text=f'[1-{config.SHOP_SLOTS}] 구매    [R] 리롤 ({config.SHOP_REROLL_PRICE}G)'
                 f'    [ENTER] 다음 스테이지',
            origin=(0, 0), position=(0, -0.3), scale=0.9,
        )

    def open(self, stage=0):
        # 아이템 가격 배수 = 1 + STEP × (현재 스테이지 / 2)
        self.price_mult = 1.0 + config.SHOP_PRICE_STAGE_STEP * (stage / 2)
        self.enabled = True
        self.roll()

    def close(self):
        self.enabled = False

    def price(self, item):
        """스테이지 배수를 반영한 실제 구매가."""
        return int(round(item['price'] * self.price_mult))

    def roll(self):
        pool = item_pool(self.stats)
        count = min(config.SHOP_SLOTS, len(pool))
        self.offers = random.sample(pool, count) + [None] * (config.SHOP_SLOTS - count)
        self.refresh()

    def reroll(self):
        if self.economy.spend(config.SHOP_REROLL_PRICE):
            fx.play_sound('reroll')
            self.roll()
        else:
            fx.play_sound('buy_fail')
        self.refresh()

    def buy(self, slot):
        item = self.offers[slot] if 0 <= slot < len(self.offers) else None
        if item is None or not self.economy.spend(self.price(item)):
            fx.play_sound('buy_fail')
            return False
        apply_item(item, self.stats, self.player)
        fx.play_sound('buy')
        self.offers[slot] = None  # 슬롯 매진
        self.refresh()
        return True

    def refresh(self):
        self.gold_label.text = f'골드: {self.economy.gold}'
        for i, label in enumerate(self.slot_labels):
            item = self.offers[i]
            if item is None:
                label.text = f'[{i + 1}] - 품절 -'
                label.color = color.gray
            else:
                label.text = f"[{i + 1}] {item['name']}  ({self.price(item)}G)\n     {item['desc']}"
                label.color = color.white

    def input(self, key):
        if not self.enabled:
            return
        if key in tuple(str(i + 1) for i in range(config.SHOP_SLOTS)):
            self.buy(int(key) - 1)
        elif key == 'r':
            self.reroll()


class PermShop(_Screen):
    """영구 업그레이드 상점 — 특수 재화로 구매, save.json에 즉시 저장."""

    def __init__(self, save, **kwargs):
        super().__init__(**kwargs)
        self.save = save
        self.title = Text(parent=self, text='영구 강화', origin=(0, 0),
                          position=(0, 0.34), scale=2)
        self.balance_label = Text(parent=self, text='', origin=(0, 0), position=(0, 0.27), scale=1.2)
        self.lines = [
            Text(parent=self, text='', origin=(-0.5, 0), position=(-0.35, 0.15 - i * 0.11), scale=1.0)
            for i in range(len(config.PERM_UPGRADES))
        ]
        self.footer = Text(
            parent=self,
            text=f'[1-{len(config.PERM_UPGRADES)}] 구매    [ENTER] 메인 메뉴',
            origin=(0, 0), position=(0, -0.32), scale=0.9,
        )

    def open(self):
        self.enabled = True
        self.refresh()

    def close(self):
        self.enabled = False

    def refresh(self):
        self.balance_label.text = f'특수 재화: {self.save.special}'
        for i, upgrade in enumerate(config.PERM_UPGRADES):
            uid = upgrade['id']
            level = self.save.level(uid)
            max_level = upgrade['max_level']
            level_text = f'Lv{level}' + (f'/{max_level}' if max_level is not None else '')
            if self.save.is_maxed(uid):
                price_text = '최대'
            else:
                price_text = f'{self.save.price(uid)} 재화'
            self.lines[i].text = (
                f"[{i + 1}] {upgrade['name']}  {level_text}  ({price_text})\n"
                f"     {upgrade['desc']}"
            )

    def input(self, key):
        if not self.enabled:
            return
        index = {str(i + 1): i for i in range(len(config.PERM_UPGRADES))}.get(key)
        if index is not None:
            ok = self.save.buy(config.PERM_UPGRADES[index]['id'])
            fx.play_sound('buy' if ok else 'buy_fail')
            self.refresh()
