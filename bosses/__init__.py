"""보스 패키지: 10종 로스터.

런 시작 시 stage_manager가 BOSS_ROSTER를 중복 없이 셔플하여
스테이지 1~10에 배정한다.
"""

from bosses.slime_king import SlimeKing
from bosses.flame_knight import FlameKnight
from bosses.crystal_gorgon import CrystalGorgon
from bosses.mech_spider import MechSpider
from bosses.storm_dragon import StormDragon
from bosses.plague_doctor import PlagueDoctor
from bosses.mirror_doll import MirrorDoll
from bosses.forge_golem import ForgeGolem
from bosses.leviathan import Leviathan
from bosses.clockwork import ClockworkGuardian

BOSS_ROSTER = [
    SlimeKing,
    FlameKnight,
    CrystalGorgon,
    MechSpider,
    StormDragon,
    PlagueDoctor,
    MirrorDoll,
    ForgeGolem,
    Leviathan,
    ClockworkGuardian,
]
