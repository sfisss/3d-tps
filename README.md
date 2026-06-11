# 3D TPS 탄막 보스 러시 로그라이트

Python 3.10+ / Ursina Engine 기반 3D TPS 탄막 보스 러시 로그라이트.

## 실행

```bash
pip install -r requirements.txt
python main.py
```

## 조작

| 입력 | 동작 |
|---|---|
| W A S D | 이동 (카메라 기준) |
| 마우스 | 에임 |
| 좌클릭 (홀드) | 자동 연사 |
| 우클릭 (홀드) | 줌 (FOV 60 → 40) |
| Left Shift | 대시 (10유닛 / 0.25초, 쿨다운 1초) |
| V | 카메라 어깨 좌/우 전환 |
| ESC | 일시정지 / 재개 |

밸런스 수치는 모두 `config.py`에 정의되어 있다.
