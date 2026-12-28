# Quaclon (쿼클론)

네 발로 상자를 집고 재고를 확인하는 드론입니다.

## 켜기

```bash
ros2 launch warehouse all.launch.py robots:=quaclon
```

## 크기

앞뒤 x 좌우 x 높이가 0.85 x 0.85 x 0.48m입니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 0이 오면 1번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 1: 부품 팔레트를 찾음 |
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 5가 오면 6번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 6: 모자란 부품 상자를 가져옴 |
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 8이 오면 9번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 9: 쌓인 상자를 확인함 |

## 가져온 코드와 모델

아직 없습니다. 가져오면 링크와 라이선스를 적습니다.
