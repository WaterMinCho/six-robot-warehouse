# TowBot (또봇)

트레일러를 달고 팔레트를 옮기는 견인차입니다. 두 번째로 오래된 main에서 고쳤습니다.

## 켜기

```bash
ros2 launch warehouse all.launch.py robots:=towbot
```

## 크기

아직 정하지 않았습니다. 지금은 앞뒤 x 좌우 x 높이가 2.2 x 0.8 x 0.5m인 상자가 대신 서 있습니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 1이 오면 2번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 2: 인계 구역에 후진으로 들어감 |
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 3이 오면 4번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 4: 작업 구역에 도착함 |

## 가져온 코드와 모델

아직 없습니다. 가져오면 링크와 라이선스를 적습니다.
