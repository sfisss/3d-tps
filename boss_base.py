"""보스 공통 베이스.

- HP / 피격(탄환 풀의 target 인터페이스) / 사망 처리
- 패턴 스케줄러: AttackPattern 객체를 register_pattern()으로 등록하면
  대기(recover) → 예고(telegraph) → 실행(execute) 순으로 순환 실행한다.
  패턴 추가 = AttackPattern 서브클래스 하나 등록 (작업 4에서 보스 9종 추가 대비).
- 텔레그래프: 모든 공격은 시전 전 예고를 가진다. 장판 경고는
  spawn_telegraph_disc(), 자세 예고는 각 패턴의 begin_telegraph()에서 연출.
- 스테이지 스케일링: HP = BOSS_HP_BASE × BOSS_HP_FINAL_MULT^((n-1)/9),
  속도/탄막 밀도 = STAGE_SCALE_BASE^(n-1) 배.
- 보스 탄환은 플레이어와 같은 탄환 풀을 'enemy' 진영으로 공유한다.
"""

import math

from ursina import Entity, Vec3, color, destroy, time

import config
import fx


def boss_max_hp(stage):
    """HP(n) = 1000 × 100^((n-1)/9) — 스테이지 1 = 1,000 / 스테이지 10 = 100,000."""
    exponent = (stage - 1) / (config.STAGE_COUNT - 1)
    return config.BOSS_HP_BASE * config.BOSS_HP_FINAL_MULT ** exponent


def stage_scale(stage):
    """탄막 밀도·탄속·보스 이동/공격 속도 배율 = 1.1^(n-1)."""
    return config.STAGE_SCALE_BASE ** (stage - 1)


class AttackPattern:
    """보스 공격 패턴 베이스. 예고(telegraph) → 실행(execute) 순으로 진행된다."""

    name = 'attack'
    telegraph_time = config.BOSS_TELEGRAPH_TIME
    recovery = 1.0          # 실행 종료 후 다음 패턴까지 대기 (속도 배율로 단축)
    late_only = False       # True면 등장 스테이지 6 이상에서만 사용

    def is_available(self, boss):
        """이번 사이클에 사용 가능한지 (후반 패턴 토글 등)."""
        return not self.late_only or boss.late_patterns_enabled

    def begin_telegraph(self, boss):
        """예고 시작: 장판 경고 표시, 자세 잡기 등."""

    def update_telegraph(self, boss, dt):
        """예고 진행 중 매 프레임."""

    def begin_execute(self, boss):
        """예고 종료, 공격 발동."""

    def update_execute(self, boss, dt):
        """실행 진행 중 매 프레임. True를 반환하면 패턴 종료."""
        return True

    def cleanup(self, boss):
        """패턴 종료/중단 시 정리 (예고 표시 제거 등)."""


class TelegraphDisc(Entity):
    """장판 공격 예고: 반투명 외곽원 + 예고 시간에 맞춰 차오르는 내부 원."""

    def __init__(self, position, radius, duration, **kwargs):
        super().__init__(
            model='circle',
            rotation_x=90,
            position=Vec3(position.x, 0.06, position.z),
            scale=radius * 2,
            color=color.rgba(1.0, 0.3, 0.2, 0.22),
            unlit=True,
            **kwargs,
        )
        self.fill = Entity(
            parent=self,
            model='circle',
            z=-0.01,                # 부모 기준 위쪽 (rotation_x=90)
            scale=0.001,
            color=color.rgba(1.0, 0.45, 0.2, 0.5),
            unlit=True,
        )
        self.duration = max(duration, 0.001)
        self.elapsed = 0.0

    def update(self):
        self.elapsed += time.dt
        self.fill.scale = max(0.001, min(1.0, self.elapsed / self.duration))


class BossBase(Entity):
    boss_name = 'BOSS'

    def __init__(self, stage, player, arena, bullet_pool,
                 hazard_parent=None, hp_override=None, **kwargs):
        super().__init__(**kwargs)
        self.stage = stage
        self.player = player
        self.arena = arena
        self.bullet_pool = bullet_pool
        self.hazard_parent = hazard_parent  # 보스 사후에도 남는 장판 등의 부모

        self.max_hp = boss_max_hp(stage)
        self.hp = hp_override if hp_override is not None else self.max_hp
        self.speed_mult = stage_scale(stage)    # 이동/공격 속도 배율
        self.density_mult = stage_scale(stage)  # 탄막 밀도 배율
        # 탄환 속도는 별도 배율 (스테이지마다 1.2배)
        self.bullet_speed_mult = config.BOSS_BULLET_SPEED_SCALE_BASE ** (stage - 1)
        self.late_patterns_enabled = stage >= config.LATE_PATTERN_STAGE

        self.hit_radius = 1.0   # 서브클래스에서 몸체 크기에 맞게 설정
        self.move_speed = 0.0   # 서브클래스 기본 이동 속도 (배율 적용 전)
        self.contact_damage = config.BOSS_CONTACT_DAMAGE  # 몸체 접촉 대미지 (보스별 0 가능)
        self.alive = True
        self.weakened = False
        self.on_defeated = None      # stage_manager가 설정: callable(boss)
        self.on_damage_dealt = None  # 경제 연결: callable(실제 입힌 대미지)

        self.patterns = []
        self.current_pattern = None
        self.minions = []               # 소환물 (자폭 거미, 분신 등)
        self.bonus_attack_speed = 1.0   # 분노 모드 등 추가 공속 배율
        self._pattern_index = -1
        self._phase = 'recover'
        self._phase_timer = config.BOSS_FIRST_ATTACK_DELAY / self.speed_mult
        self._contact_timer = 0.0
        self._stagger_timer = 0.0

        bullet_pool.register_target(self, hit_by='player')

    # ── 몸체 / 위치 헬퍼 ──────────────────────────────────
    def build_body(self, radius, tint, height=None):
        """단순 구체 몸체 생성 + 피격 반경/중심 높이 설정. 장식은 서브클래스에서."""
        self.hit_radius = radius
        self.y = height if height is not None else radius
        self.body = Entity(parent=self, model='sphere', color=tint, scale=radius * 2)
        return self.body

    @property
    def ground_position(self):
        return Vec3(self.x, 0, self.z)

    # ── 패턴 스케줄러 ─────────────────────────────────────
    def register_pattern(self, pattern):
        self.patterns.append(pattern)

    def update(self):
        if not self.alive:
            return
        dt = time.dt
        if self._stagger_timer > 0:  # 경직: 이동/패턴 정지
            self._stagger_timer -= dt
            return
        self._tick_contact_damage(dt)

        if self._phase == 'recover':
            self.recover_move(dt)
            # 약화 상태: 공격 빈도 50% 감소 (대기 시간이 절반 속도로 줄어든다)
            attack_rate = self.bonus_attack_speed
            if self.weakened:
                attack_rate *= config.BOSS_WEAKEN_ATTACK_MULT
            self._phase_timer -= dt * attack_rate
            if self._phase_timer <= 0:
                self._start_next_pattern()
        elif self._phase == 'telegraph':
            self.current_pattern.update_telegraph(self, dt)
            self._phase_timer -= dt
            if self._phase_timer <= 0:
                self._phase = 'execute'
                self.current_pattern.begin_execute(self)
        elif self._phase == 'execute':
            if self.current_pattern.update_execute(self, dt):
                self.current_pattern.cleanup(self)
                self._phase = 'recover'
                self._phase_timer = (self.current_pattern.recovery
                                     / (self.speed_mult * self.bonus_attack_speed))
                self.current_pattern = None

    def _start_next_pattern(self):
        available = [p for p in self.patterns if p.is_available(self)]
        if not available:
            self._phase_timer = config.BOSS_PATTERN_RETRY_DELAY
            return
        self._pattern_index = (self._pattern_index + 1) % len(available)
        self.current_pattern = available[self._pattern_index]
        self._phase = 'telegraph'
        self._phase_timer = self.current_pattern.telegraph_time
        self.current_pattern.begin_telegraph(self)

    def stagger(self, duration):
        """경직: 현재 패턴을 중단하고 duration 동안 행동 정지 (거울 기믹 보상)."""
        if not self.alive:
            return
        if self.current_pattern:
            self.current_pattern.cleanup(self)
            self.current_pattern = None
        self._phase = 'recover'
        self._phase_timer = max(self._phase_timer, 0.2)
        self._stagger_timer = duration

    @property
    def aim_locked(self):
        """추적형 예고의 조준 고정: 발동 전 마지막 구간은 방향을 바꾸지 않아
        플레이어에게 회피할 시간(BOSS_AIM_LOCK_TIME)을 보장한다."""
        return (self._phase == 'telegraph'
                and self._phase_timer <= config.BOSS_AIM_LOCK_TIME)

    # ── 기본 행동 (대기 중) ────────────────────────────────
    def recover_move(self, dt):
        """패턴 대기 중 기본 행동: 플레이어 추적. 서브클래스에서 교체 가능."""
        self.chase_player(dt)

    def chase_player(self, dt, speed=None):
        speed = (speed if speed is not None else self.move_speed) * self.speed_mult
        if self.weakened:
            speed *= config.BOSS_WEAKEN_SPEED_MULT
        to_player = self.player.world_position - self.world_position
        to_player.y = 0
        distance = to_player.length()
        if distance < 0.01:
            return
        direction = to_player / distance
        self.position += direction * min(speed * dt, distance)
        self.position = self.arena.clamp_inside(self.position, self.hit_radius)
        self.face_player()

    def face_player(self):
        to_player = self.player.world_position - self.world_position
        if abs(to_player.x) + abs(to_player.z) > 0.01:
            self.rotation_y = math.degrees(math.atan2(to_player.x, to_player.z))

    # ── 텔레그래프 / 탄환 헬퍼 ─────────────────────────────
    def spawn_telegraph_disc(self, position, radius, duration=None):
        """착지/장판 경고 원을 띄운다. 제거는 패턴의 cleanup()이 책임진다."""
        return TelegraphDisc(
            position, radius,
            duration if duration is not None else config.BOSS_TELEGRAPH_TIME,
        )

    def fire_bullet(self, position, direction, damage, speed=None, radius=None, **mods):
        """보스 탄환 발사 — 플레이어와 같은 풀을 'enemy' 진영으로 공유한다.

        mods: 유도(homing_target/turn_rate), 명중 효과(hit_effect),
        분열(split_count), 정지/재가속(freeze_after/freeze_duration) 등.
        """
        speed = (speed if speed is not None else config.BOSS_BULLET_SPEED) * self.bullet_speed_mult
        radius = radius if radius is not None else config.BOSS_BULLET_RADIUS
        return self.bullet_pool.spawn(position, direction, damage,
                                      faction='enemy', speed=speed, radius=radius, **mods)

    @property
    def muzzle_position(self):
        """탄환 발사 기준점 (몸체 중심)."""
        return Vec3(self.world_position)

    def aim_at_player(self):
        """플레이어 몸 중심을 향한 단위 벡터."""
        target = self.player.world_position + Vec3(0, config.PLAYER_HEIGHT / 2, 0)
        direction = target - self.muzzle_position
        if direction.length() < 0.001:
            return Vec3(0, 0, 1)
        return direction.normalized()

    # ── 접촉 대미지 ───────────────────────────────────────
    def _tick_contact_damage(self, dt):
        self._contact_timer = max(0.0, self._contact_timer - dt)
        if self._contact_timer > 0 or not self.player.enabled:
            return
        if self.y - self.hit_radius > config.PLAYER_HEIGHT:
            return  # 점프 등으로 공중에 떠 있으면 접촉 없음
        to_player = self.player.world_position - self.world_position
        to_player.y = 0
        if to_player.length() <= self.hit_radius + config.PLAYER_RADIUS:
            self.player.take_damage(self.contact_damage)
            self._contact_timer = config.BOSS_CONTACT_INTERVAL

    # ── 피격 / 사망 ───────────────────────────────────────
    def take_damage(self, amount):
        if not self.alive:
            return
        if self.weakened:  # 탈출 기믹 발동 중: 받는 피해 +50%
            amount *= config.BOSS_WEAKEN_DAMAGE_TAKEN_MULT
        dealt = min(amount, self.hp)  # 초과분(오버킬)은 골드 적립에서 제외
        self.hp -= dealt
        if self.on_damage_dealt:
            self.on_damage_dealt(dealt)
        fx.play_sound('boss_hit')
        if self.hp <= 0:
            self.hp = 0
            self.die()
        else:
            self.on_damaged()

    def on_damaged(self):
        """피격 후 후크 (서브클래스: 분열 등 HP 트리거 패턴)."""

    def die(self):
        """사망 처리: 찌부러지는 연출 후 제거, 스테이지 매니저에 통지."""
        self._deactivate()
        fx.burst(self.world_position, color.white, count=14, speed=10, size=0.25)
        fx.play_sound('boss_death')
        self.animate_scale_y(0.05, duration=config.BOSS_DEATH_ANIM_TIME)
        self.animate_y(0.1, duration=config.BOSS_DEATH_ANIM_TIME)
        destroy(self, delay=config.BOSS_DEATH_ANIM_TIME + 0.05)
        if self.on_defeated:
            self.on_defeated(self)

    def despawn(self):
        """통지/연출 없이 즉시 제거 (스테이지 강제 전환용)."""
        self._deactivate()
        destroy(self)

    def _deactivate(self):
        self.alive = False
        self.bullet_pool.unregister_target(self)
        if self.current_pattern:
            self.current_pattern.cleanup(self)
            self.current_pattern = None
        for minion in list(self.minions):
            minion.despawn()
        self.minions = []

    # ── 약화 상태 (탈출 장치 작동 중) ──────────────────────
    def set_weakened(self, weakened):
        """공격 빈도 50% 감소 + 이동 속도 50% 감소. 탈출 제한 시간 동안 유지."""
        self.weakened = weakened
