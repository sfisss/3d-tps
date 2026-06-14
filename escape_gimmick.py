"""탈출 기믹: 보스마다 다른 "탈출 목표"를 수행하면 탈출구가 열린다.

공통 규칙:
- 기믹 오브젝트는 스테이지 시작부터 발광(펄스)으로 구분되고, 보스 조준
  사선에서 벗어난 위치(가장자리 띠/벽면/상공)에 배치된다 — 우연 달성 방지.
- 골드 페널티(×0.8)는 마지막 목표를 달성해 탈출구가 열리는 순간에만 확정.
  1~2개를 실수로 부숴도 손해가 없다.
- 진행도는 스테이지 내 유지된다 (중간에 싸우다 나중에 마저 완성해도 됨).
  단 탈출구 개방은 스테이지당 1회 — 시간 초과 후 재개방 불가.
- 보스 약화는 탈출구 개방과 동시에 발동 (기믹 수행 중에는 정상 공격).

보스 → 기믹 매핑은 gimmick_for()로 조회한다 (stage_manager가 사용).
"""

import math
import random

from ursina import Entity, Vec3, color, destroy, time

import config
import fx
from arena import GATE_DIRECTIONS
from bosses.common import ChargeAttack, horizontal_distance


class GimmickTarget(Entity):
    """발광 사격 표적: 플레이어 탄에 맞고, HP 소진 시 파괴 → 기믹 진행."""

    def __init__(self, gimmick, position, hp, radius, tint,
                 model='sphere', body_scale=None, destroy_sound='minion_death',
                 **kwargs):
        super().__init__(position=position, **kwargs)
        self.gimmick = gimmick
        self.hp = hp
        self.hit_radius = radius
        self.tint = tint
        self.destroy_sound = destroy_sound
        self.alive = True
        self.hittable = True
        self.body = Entity(
            parent=self, model=model, color=tint, unlit=True,
            scale=body_scale if body_scale is not None else radius * 2,
        )
        self._base_scale = Vec3(*self.body.scale)
        self._pulse = random.uniform(0, math.pi * 2)
        gimmick.bullet_pool.register_target(self, hit_by='player')

    def update(self):
        if not self.alive:
            return
        # 발광 펄스: 기믹 오브젝트임을 멀리서도 알아볼 수 있게
        self._pulse += time.dt * 5
        self.body.scale = self._base_scale * (1 + 0.08 * math.sin(self._pulse))

    def take_damage(self, amount):
        if not self.alive:
            return
        self.hp -= amount
        fx.burst(self.world_position, self.tint, count=3, speed=4, size=0.1)
        if self.hp <= 0:
            fx.burst(self.world_position, self.tint, count=10, speed=8)
            fx.play_sound(self.destroy_sound)
            gimmick = self.gimmick
            self.despawn()
            gimmick.on_target_destroyed(self)

    def despawn(self):
        self.alive = False
        self.gimmick.bullet_pool.unregister_target(self)
        destroy(self)


class EscapeGimmick(Entity):
    """기믹 베이스: 진행도(progress/required) 관리 + 완료 시 탈출구 개방."""

    hud_label = 'ESCAPE'
    required = 3

    def __init__(self, manager, **kwargs):
        super().__init__(**kwargs)
        self.manager = manager
        self.arena = manager.arena
        self.player = manager.player
        self.bullet_pool = manager.bullet_pool
        self.progress = 0
        self.done = False
        self.targets = []
        self.build()

    @property
    def boss(self):
        return self.manager.bosses[0] if self.manager.bosses else None

    def build(self):
        """기믹 오브젝트 배치 (서브클래스에서 구현)."""

    def edge_points(self, count, margin=None):
        """가장자리 띠(장애물 금지 구역 바깥쪽)에 균등 간격으로 배치할 좌표."""
        margin = config.GIMMICK_EDGE_MARGIN if margin is None else margin
        base = random.uniform(0, 360)
        points = []
        for i in range(count):
            rad = math.radians(base + 360 * i / count)
            d = Vec3(math.sin(rad), 0, math.cos(rad))
            bound = self.arena.inner_half - margin
            if self.arena.shape == 'circle':
                points.append(Vec3(d.x * bound, 0, d.z * bound))
            else:  # 사각: 방향을 내접 사각형 둘레로 투영
                k = bound / max(abs(d.x), abs(d.z))
                points.append(Vec3(d.x * k, 0, d.z * k))
        return points

    def add_progress(self, n=1):
        if self.done:
            return
        self.progress = min(self.required, self.progress + n)
        if self.progress >= self.required:
            self.done = True
            self.deactivate()
            self.manager.open_escape()

    def on_target_destroyed(self, target):
        if target in self.targets:
            self.targets.remove(target)
        self.add_progress()

    def deactivate(self):
        """완료/스테이지 정리 시 남은 오브젝트 제거."""
        for target in list(self.targets):
            target.despawn()
        self.targets = []

    def despawn(self):
        self.deactivate()
        destroy(self)


class ShootTargets(EscapeGimmick):
    """분산 표적 사격형 기믹의 공통 베이스 (배치/모양은 클래스 속성으로)."""

    count = 3
    target_hp = config.GIMMICK_TARGET_HP
    target_radius = 0.9
    target_height = None    # 표적 중심 높이 (기본: 반경)
    body_model = 'sphere'
    body_scale = None
    tint = color.cyan
    destroy_sound = 'minion_death'

    def build(self):
        height = (self.target_height if self.target_height is not None
                  else self.target_radius)
        for point in self.placement_points():
            self.targets.append(GimmickTarget(
                self, Vec3(point.x, height, point.z), self.target_hp,
                self.target_radius, self.tint,
                model=self.body_model, body_scale=self.body_scale,
                destroy_sound=self.destroy_sound, parent=self,
            ))

    def placement_points(self):
        return self.edge_points(self.count)


# ── 보스별 기믹 ───────────────────────────────────────────
class SlimeCrystals(ShootTargets):
    """슬라임 킹: 가장자리에 분산된 점액 결정 3개를 사격으로 파괴."""

    hud_label = '점액 결정 파괴'
    required = config.GIMMICK_SLIME_CRYSTALS
    count = config.GIMMICK_SLIME_CRYSTALS
    target_radius = 1.0
    target_height = 1.1
    body_model = 'cube'
    body_scale = (1.0, 2.2, 1.0)
    tint = color.rgb(0.35, 1.0, 0.5)
    destroy_sound = 'slime_break'


class FlamePillars(EscapeGimmick):
    """화염 기사: 직선 돌진을 낡은 석주 2개에 유도해 충돌·붕괴시킨다.

    돌진은 참격과 교대로 약 5초마다 돌아온다 (FLAME_CHARGE_RECOVERY 참고)
    — 숙련 시 15초 내 2회 유도 가능.
    """

    hud_label = '돌진을 석주로 유도'
    required = config.GIMMICK_PILLAR_COUNT

    def build(self):
        self.pillars = []
        for point in self.edge_points(config.GIMMICK_PILLAR_COUNT):
            pillar = Entity(parent=self, position=Vec3(point.x, 0, point.z))
            Entity(  # 석주 본체
                parent=pillar, model='cube', color=color.rgb(0.52, 0.48, 0.4),
                texture='white_cube', scale=(1.7, 4.4, 1.7), position=(0, 2.2, 0),
            )
            Entity(  # 발광 띠
                parent=pillar, model='cube', unlit=True,
                color=color.rgb(1.0, 0.75, 0.25),
                scale=(1.85, 0.35, 1.85), position=(0, 3.6, 0),
            )
            self.pillars.append(pillar)

    def update(self):
        if self.done:
            return
        for boss in self.manager.bosses:
            pattern = boss.current_pattern
            if not (isinstance(pattern, ChargeAttack) and boss._phase == 'execute'
                    and getattr(pattern, '_state', '') == 'charging'):
                continue
            for pillar in list(self.pillars):
                if horizontal_distance(boss.world_position, pillar.world_position) \
                        <= boss.hit_radius + config.GIMMICK_PILLAR_RADIUS:
                    self.pillars.remove(pillar)
                    fx.burst(pillar.world_position + Vec3(0, 2, 0),
                             color.rgb(0.7, 0.65, 0.55), count=14, speed=9)
                    fx.play_sound('knight_break')
                    destroy(pillar)
                    self.add_progress()

    def deactivate(self):
        for pillar in self.pillars:
            destroy(pillar)
        self.pillars = []


class OrbitingCrystals(EscapeGimmick):
    """크리스탈 고르곤: 상공을 궤도 비행하는 부유 수정 3개 격파."""

    hud_label = '궤도 수정 격파'
    required = config.GIMMICK_ORBIT_COUNT

    def build(self):
        self._angle = random.uniform(0, 360)
        for i in range(config.GIMMICK_ORBIT_COUNT):
            target = GimmickTarget(
                self, Vec3(0, config.GIMMICK_ORBIT_HEIGHT, 0),
                config.GIMMICK_TARGET_HP, 1.0, color.rgb(0.8, 0.6, 1.0),
                model='cube', body_scale=(1.2, 1.8, 1.2),
                destroy_sound='glass_break', parent=self,
            )
            target.orbit_offset = 360 * i / config.GIMMICK_ORBIT_COUNT
            self.targets.append(target)

    def update(self):
        if self.done:
            return
        self._angle += config.GIMMICK_ORBIT_SPEED * time.dt
        radius = min(config.GIMMICK_ORBIT_RADIUS, self.arena.inner_half - 4)
        for target in self.targets:
            rad = math.radians(self._angle + target.orbit_offset)
            target.position = Vec3(math.sin(rad) * radius,
                                   config.GIMMICK_ORBIT_HEIGHT,
                                   math.cos(rad) * radius)


class PowerNodes(ShootTargets):
    """기계 거미: 4면 벽의 전력 노드 중 3개 파괴 — 아레나를 돌며 사격."""

    hud_label = '벽 전력 노드 3개 파괴'
    required = config.GIMMICK_NODE_REQUIRED
    target_radius = 0.9
    target_height = 2.4
    tint = color.rgb(1.0, 0.85, 0.2)
    destroy_sound = 'node_break'

    def placement_points(self):
        inset = self.arena.inner_half - 0.8
        return [Vec3(u.x * inset, 0, u.z * inset) for u in GATE_DIRECTIONS.values()]


class LightningRods(EscapeGimmick):
    """뇌운 드래곤: 낙뢰 폭격을 피뢰침 2개에 유도한다.

    피뢰침 옆에서 낙뢰 텔레그래프를 받은 뒤 직전에 대시로 이탈 —
    낙뢰 지점이 피뢰침 GIMMICK_ROD_CATCH_RADIUS 안이면 적중.
    """

    hud_label = '낙뢰를 피뢰침으로 유도'
    required = config.GIMMICK_ROD_COUNT

    def build(self):
        self.rods = []
        for point in self.edge_points(config.GIMMICK_ROD_COUNT):
            rod = Entity(parent=self, position=Vec3(point.x, 0, point.z))
            Entity(  # 피뢰침 기둥
                parent=rod, model='cube', color=color.rgb(0.55, 0.55, 0.6),
                scale=(0.25, 5.0, 0.25), position=(0, 2.5, 0),
            )
            Entity(  # 발광 첨두
                parent=rod, model='sphere', unlit=True,
                color=color.rgb(1.0, 1.0, 0.4), scale=0.7, position=(0, 5.2, 0),
            )
            self.rods.append(rod)
        self._pattern = None
        if self.boss:  # 낙뢰 패턴에 지점 알림 훅을 단다
            for pattern in self.boss.patterns:
                if getattr(pattern, 'name', '') == 'lightning_bolts':
                    pattern.on_strike = self._on_strike
                    self._pattern = pattern

    def _on_strike(self, boss, points):
        if self.done:
            return
        for rod in list(self.rods):
            if any(horizontal_distance(point, rod.world_position)
                   <= config.GIMMICK_ROD_CATCH_RADIUS for point in points):
                self.rods.remove(rod)
                fx.burst(rod.world_position + Vec3(0, 4, 0),
                         color.rgb(1.0, 1.0, 0.5), count=12, speed=10)
                fx.play_sound('rod_strike')
                destroy(rod)
                self.add_progress()

    def deactivate(self):
        if self._pattern:
            self._pattern.on_strike = None
            self._pattern = None
        for rod in self.rods:
            destroy(rod)
        self.rods = []


class FlaskIntercept(EscapeGimmick):
    """역병 의사: 느린 유도 독병 3개를 공중에서 사격으로 요격."""

    hud_label = '독병 3개 공중 요격'
    required = config.GIMMICK_FLASK_INTERCEPTS

    def build(self):
        self._hits = {}  # 독병 탄환 → 누적 명중 수

    def update(self):
        if self.done:
            return
        active = self.bullet_pool.active
        # 역병 의사의 유도탄(독병)만 요격 대상
        flasks = [b for b in active if b.faction == 'enemy' and b.turn_rate > 0]
        if not flasks:
            self._hits = {}  # 활성 독병 없음 → 누적 카운트 정리
            return
        flask_set = set(flasks)
        self._hits = {b: n for b, n in self._hits.items() if b in flask_set}
        shots = [b for b in active if b.faction == 'player']
        for flask in flasks:
            for shot in shots:
                if not (flask.enabled and shot.enabled):
                    continue
                reach = flask.radius + shot.radius
                if (flask.world_position - shot.world_position).length_squared() \
                        <= reach * reach:
                    fx.burst(flask.world_position, color.rgb(0.5, 1.0, 0.35),
                             count=5, speed=5)
                    if not shot.pierce:
                        shot.despawn()
                    self._hits[flask] = self._hits.get(flask, 0) + 1
                    if self._hits[flask] >= config.GIMMICK_FLASK_HP:  # 5번 맞으면 파괴
                        fx.burst(flask.world_position, color.rgb(0.5, 1.0, 0.35),
                                 count=8, speed=7)
                        fx.play_sound('flask_break')
                        flask.despawn()
                        self._hits.pop(flask, None)
                        self.add_progress()
                    break


class Mirrors(ShootTargets):
    """거울 인형: 가장자리의 거울 3개 파괴 — 파괴 시 보스 1초 경직(보상)."""

    hud_label = '거울 파괴'
    required = config.GIMMICK_MIRROR_COUNT
    count = config.GIMMICK_MIRROR_COUNT
    target_radius = 1.0
    target_height = 1.4
    body_model = 'cube'
    body_scale = (1.8, 2.6, 0.25)
    tint = color.rgb(0.75, 0.92, 1.0)
    destroy_sound = 'mirror_break'

    def build(self):
        super().build()
        for target in self.targets:  # 거울 면이 중앙을 향하게
            target.rotation_y = math.degrees(math.atan2(-target.x, -target.z))

    def on_target_destroyed(self, target):
        for boss in self.manager.bosses:
            boss.stagger(config.GIMMICK_MIRROR_STUN)
        super().on_target_destroyed(target)


class CoolingValves(EscapeGimmick):
    """대장장이 골렘: 냉각 밸브 3개를 터치(즉발, 정지 0초)해 용광로 냉각."""

    hud_label = '냉각 밸브 작동'
    required = config.GIMMICK_VALVE_COUNT

    def build(self):
        self.valves = []
        for point in self.edge_points(config.GIMMICK_VALVE_COUNT):
            valve = Entity(parent=self, position=Vec3(point.x, 0, point.z))
            Entity(  # 밸브 본체
                parent=valve, model='cube', color=color.rgb(0.35, 0.4, 0.5),
                scale=(0.9, 1.0, 0.9), position=(0, 0.5, 0),
            )
            Entity(  # 발광 핸들
                parent=valve, model='sphere', unlit=True, color=color.cyan,
                scale=0.55, position=(0, 1.3, 0),
            )
            self.valves.append(valve)

    def update(self):
        if self.done or not self.player.enabled:
            return
        for valve in list(self.valves):
            if horizontal_distance(self.player.world_position,
                                   valve.world_position) <= config.GIMMICK_VALVE_RADIUS:
                self.valves.remove(valve)
                fx.burst(valve.world_position + Vec3(0, 1, 0), color.cyan,
                         count=10, speed=7)
                fx.play_sound('valve')
                destroy(valve)
                self.add_progress()

    def deactivate(self):
        for valve in self.valves:
            destroy(valve)
        self.valves = []


class FloodChains(ShootTargets):
    """리바이어던: 수문을 묶은 수직 사슬 3개를 사격으로 절단 (큰 표적 속사)."""

    hud_label = '수문 사슬 절단'
    required = config.GIMMICK_CHAIN_COUNT
    count = config.GIMMICK_CHAIN_COUNT
    target_hp = config.GIMMICK_CHAIN_HP
    target_radius = config.GIMMICK_CHAIN_RADIUS
    target_height = 3.2
    body_model = 'cube'
    body_scale = (0.5, 6.4, 0.5)
    tint = color.rgb(0.6, 0.9, 1.0)
    destroy_sound = 'chain_cut'


class _Gear(GimmickTarget):
    """순서 사격용 톱니: HP 대신 명중 순서를 판정한다. 틀려도 파괴되지 않는다."""

    def __init__(self, gimmick, index, position, tint, **kwargs):
        super().__init__(gimmick, position, hp=1, radius=1.1, tint=tint,
                         model='cube', body_scale=(2.0, 2.0, 0.4), **kwargs)
        self.index = index

    def take_damage(self, amount):
        if self.alive and self.hittable:
            self.gimmick.gear_hit(self)


class OrderedGears(EscapeGimmick):
    """시계탑 수호자: 벽면 대형 톱니 3개를 빨→초→파 순서로 사격.

    순서가 틀리면 진행만 초기화된다 (그 외 페널티 없음).
    """

    hud_label = '톱니 순서대로 사격: 빨-초-파'
    required = config.GIMMICK_GEAR_COUNT
    ORDER_TINTS = [
        color.rgb(1.0, 0.25, 0.2),   # 빨
        color.rgb(0.25, 1.0, 0.35),  # 초
        color.rgb(0.3, 0.55, 1.0),   # 파
    ]

    def build(self):
        points = self.edge_points(len(self.ORDER_TINTS), margin=1.5)
        for i, (point, tint) in enumerate(zip(points, self.ORDER_TINTS)):
            gear = _Gear(self, i, Vec3(point.x, 3.0, point.z), tint, parent=self)
            gear.rotation_y = math.degrees(math.atan2(-point.x, -point.z))
            self.targets.append(gear)

    def gear_hit(self, gear):
        if self.done:
            return
        if gear.index == self.progress:
            gear.hittable = False
            gear.body.color = color.rgb(0.25, 0.25, 0.25)  # 처리된 톱니는 어두워진다
            fx.burst(gear.world_position, gear.tint, count=8, speed=6)
            fx.play_sound('gear_hit')
            self.add_progress()
        else:
            # 순서가 틀리면 진행만 초기화 — 톱니는 그대로 남는다
            self.progress = 0
            for other in self.targets:
                other.hittable = True
                other.body.color = other.tint
            fx.play_sound('boss_hit')


# ── 보스 → 기믹 매핑 ──────────────────────────────────────
_GIMMICKS = {
    'SlimeKing': SlimeCrystals,
    'FlameKnight': FlamePillars,
    'CrystalGorgon': OrbitingCrystals,
    'MechSpider': PowerNodes,
    'StormDragon': LightningRods,
    'PlagueDoctor': FlaskIntercept,
    'MirrorDoll': Mirrors,
    'ForgeGolem': CoolingValves,
    'Leviathan': FloodChains,
    'ClockworkGuardian': OrderedGears,
}


def gimmick_for(boss_cls):
    """보스 클래스 → 탈출 기믹 클래스 (분열체 등 미등록 보스는 None)."""
    return _GIMMICKS.get(boss_cls.__name__)
