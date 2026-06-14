"""경제: 골드(런 내 재화) 적립/페널티/정산 + 특수 재화(영구 재화) 전환.

- 대미지 골드는 스테이지 단위로 실시간 적립되고(stage_gold),
  스테이지 종료 시 페널티 배율을 곱해 보유 골드(gold)로 정산된다.
- 스테이지 배수는 곱연산: 사망 ×0.5(페널티), 탈출 ×1.1(보너스).
  탈출은 추가로 보유 골드에도 ×1.1을 즉시 곱한다.
- 특수 재화 전환 기준 = 보유 골드 + 상점에서 쓴 골드 × SPENT_GOLD_CONVERT_RATIO
  (상점 소비가 손해만 되지 않도록 소모분의 일부도 전환에 포함).
"""

import math

import config


class Economy:
    def __init__(self):
        self.gold = 0
        self.spent = 0          # 런 동안 상점에서 쓴 골드 (재화 전환에 일부 포함)
        self.stage_gold = 0.0
        self.stage_penalty = 1.0

    def start_run(self, seed_gold=0):
        self.gold = seed_gold
        self.spent = 0
        self.start_stage()

    def start_stage(self):
        self.stage_gold = 0.0
        self.stage_penalty = 1.0

    # ── 적립 ─────────────────────────────────────────────
    def add_damage_gold(self, damage):
        """보스(분열체 포함)에게 입힌 대미지 1당 0.1골드, 실시간 적립."""
        self.stage_gold += damage * config.GOLD_PER_DAMAGE

    def add_kill_bonus(self, boss_total_hp):
        """처치 보너스: 해당 보스 최대 HP × 0.05 (스테이지당 1회)."""
        self.stage_gold += boss_total_hp * config.KILL_BONUS_HP_RATIO

    # ── 페널티 (곱연산) ───────────────────────────────────
    def apply_death_penalty(self):
        self.stage_penalty *= config.DEATH_GOLD_PENALTY

    def apply_escape_bonus(self):
        """탈출 기믹 완료 순간 확정: 스테이지 보상 배수 ×1.1 + 보유 골드 ×1.1."""
        self.stage_penalty *= config.ESCAPE_GOLD_BONUS
        self.gold = math.floor(self.gold * config.ESCAPE_HELD_GOLD_BONUS)

    # ── 정산 / 소비 ───────────────────────────────────────
    def settle_stage(self):
        """스테이지 종료: 적립 골드 × 페널티(내림)를 보유 골드에 더한다."""
        earned = math.floor(self.stage_gold * self.stage_penalty)
        self.gold += earned
        self.start_stage()
        return earned

    def spend(self, amount):
        if self.gold < amount:
            return False
        self.gold -= amount
        self.spent += amount
        return True

    @property
    def display_gold(self):
        """HUD 표시용: 확정 골드 + 진행 중 스테이지 적립분(페널티 반영)."""
        return self.gold + math.floor(self.stage_gold * self.stage_penalty)

    # ── 특수 재화 전환 ────────────────────────────────────
    @staticmethod
    def conversion_rate(lives_forfeited):
        """N% = 기본 10% + 최종 스테이지 진입 시 차감된 목숨 × 5%."""
        return (config.SPECIAL_BASE_RATE
                + lives_forfeited * config.SPECIAL_RATE_PER_FORFEITED_LIFE)

    def convert_to_special(self, lives_forfeited, cleared):
        """런 종료: (보유 골드 + 소모 골드 × 50%)의 N% 전환(소수점 버림).

        클리어 보너스 ×1.5는 보유 골드에만 적용.
        반환: (전환량, 적용된 비율)
        """
        rate = self.conversion_rate(lives_forfeited)
        base_gold = (self.gold * (config.CLEAR_GOLD_BONUS if cleared else 1.0)
                     + self.spent * config.SPENT_GOLD_CONVERT_RATIO)
        return math.floor(base_gold * rate), rate
