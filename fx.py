"""간단한 시각 이펙트 + 사운드.

- burst(): 작은 파편이 퍼지며 사라지는 범용 이펙트 (피격/처치/대시/탈출).
- play_sound(name): 논리 훅 이름을 game_sound/<파일>.mp3 로 매핑해 재생.
  매핑에 없는 훅은 no-op (사일런트) — 파일이 없어도 게임은 정상 동작한다.
- play_bgm(track)/stop_bgm(): 루프 배경음악 (같은 트랙이면 재시작하지 않는다).
"""

import math
import os
import random

from ursina import Audio, Entity, Vec3, color, destroy, time

import config

# 논리 훅 이름 → game_sound/ 안의 파일 이름(확장자 제외).
# 같은 파일을 여러 훅이 공유할 수 있고, 여기 없는 훅은 무음 처리된다.
_SOUND_FILES = {
    # 플레이어
    'shoot': 'gunshot', 'shotgun': 'shotgun', 'dash': 'dash', 'dodge': 'dodge',
    'player_hit': 'touch', 'player_death': 'death',
    # 보스 공통
    'boss_appear': 'start', 'boss_hit': 'bosstouch', 'boss_death': 'bossdeath',
    'escape_open': 'debuff',          # 탈출구 개방 = 보스 약화 순간
    # 슬라임 킹
    'slime_jump': 'jump', 'slime_slam': 'jumpdown', 'slime_puddle': 'slime',
    'slime_split': 'slime', 'slime_break': 'slimedestroy',
    # 화염 기사
    'charge': 'rush', 'slash': 'sword', 'knight_break': 'knightdestroy',
    # 크리스탈 고르곤
    'crystal_shot': 'laserSmall', 'laser_charge': 'charge', 'laser_fire': 'laser',
    'glass_break': 'glassdestroy',
    # 기계 거미
    'spider_gun': 'spidergun', 'web_shot': 'spider2', 'node_break': 'spiderdestroy',
    'explosion': 'explosion',         # 자폭 거미 + 골렘 충격파 공용
    # 뇌운 드래곤
    'thunder': 'thunder', 'lightning': 'lightning', 'breath': 'breathing',
    'rod_strike': 'lightningshot',
    # 역병 의사
    'flask_throw': 'throw', 'flask_land': 'glassx', 'gas': 'gas',
    'flask_break': 'bottle-breaking',
    # 거울 인형
    'teleport': 'warp', 'mirror_break': 'mirrordestroy',
    # 대장장이 골렘
    'shockwave': 'explosion', 'lava_warn': 'earthquake', 'lava': 'lava', 'valve': 'valve',
    # 심해어 리바이어던
    'dive': 'dive', 'splash': 'splash', 'water': 'water',
    'wave': 'waterwhoosh', 'vortex': 'waterwhoosh',   # 해일/소용돌이 공용
    'chain_cut': 'chain',             # 사슬 절단 (탈출 기믹)
    # 시계탑 수호자
    'boss_barrage': 'bossshot', 'time_haste': 'windup', 'time_slow': 'winddown',
    'reaccel': 'shotwhoosh', 'gear_hit': 'core',
    # 탈출 공통
    'gate_close': 'doorclose', 'escape_success': 'open',
    # 경제 / 진행
    'run_clear': 'clear',
    # 상점 / UI
    'buy': 'cash', 'buy_fail': 'nocash', 'reroll': 'roll', 'hover': 'softclick',
    'pause': 'menu',
}

_sound_cache = {}

# 보스/적이 내는 효과음 (그 외 효과음은 모두 'player' 채널로 분류).
_ENEMY_SOUNDS = {
    'boss_appear', 'boss_hit', 'boss_death',
    'slime_jump', 'slime_slam', 'slime_puddle', 'slime_split',
    'charge', 'slash', 'crystal_shot', 'laser_charge', 'laser_fire',
    'spider_gun', 'web_shot', 'explosion', 'thunder', 'lightning', 'breath',
    'gas', 'flask_throw', 'flask_land', 'teleport', 'shockwave', 'lava_warn',
    'lava', 'dive', 'splash', 'water', 'wave', 'vortex',
    'boss_barrage', 'time_haste', 'time_slow', 'reaccel',
}

# 채널별 음량 배율 (0~1) — 설정 슬라이더로 조절, save에서 초기화.
_channel_volume = {'player': 1.0, 'enemy': 1.0, 'music': 1.0}


def _category(name):
    return 'enemy' if name in _ENEMY_SOUNDS else 'player'


def set_channel_volume(channel, value):
    """채널(player/enemy/music) 음량 배율 설정. music은 재생 중 BGM에도 즉시 반영."""
    _channel_volume[channel] = max(0.0, min(1.0, value))
    if channel == 'music' and _bgm is not None and _bgm.clip:
        _bgm.volume = config.BGM_VOLUME * _channel_volume['music']


def _audio_path(file_stem):
    return os.path.join(config.SOUND_DIR, f'{file_stem}.mp3')


def play_sound(name):
    """논리 훅 이름을 mp3 파일로 매핑해 재생. 매핑/파일 없으면 no-op."""
    if name not in _sound_cache:
        file_stem = _SOUND_FILES.get(name)
        path = _audio_path(file_stem) if file_stem else None
        try:
            _sound_cache[name] = (
                Audio(path, autoplay=False, volume=config.SFX_VOLUME)
                if path and os.path.exists(path) else None)
        except Exception:
            _sound_cache[name] = None
    sound = _sound_cache[name]
    if sound and sound.clip:   # 클립 로드 실패(파일 없음) 시 무음 처리
        sound.volume = config.SFX_VOLUME * _channel_volume[_category(name)]
        sound.play()


_bgm = None
_bgm_track = None


def play_bgm(track):
    """루프 배경음악 재생. 이미 같은 트랙이 재생 중이면 유지(재시작 안 함)."""
    global _bgm, _bgm_track
    if track == _bgm_track and _bgm is not None:
        return
    stop_bgm()
    path = _audio_path(track)
    if not os.path.exists(path):
        return
    try:
        clip = Audio(path, autoplay=True, loop=True,
                     volume=config.BGM_VOLUME * _channel_volume['music'])
        _bgm = clip if clip.clip else None   # 클립 로드 실패 시 무음 처리
        _bgm_track = track if _bgm is not None else None
    except Exception:
        _bgm, _bgm_track = None, None


def stop_bgm():
    """현재 배경음악 정지/해제."""
    global _bgm, _bgm_track
    if _bgm is not None:
        try:
            _bgm.stop(destroy=True)
        except Exception:
            pass
    _bgm, _bgm_track = None, None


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
