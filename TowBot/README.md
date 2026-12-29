# TowBot (또봇)

트레일러로 팔레트를 옮기는 견인차입니다.

## 실행

```bash
ros2 launch warehouse all.launch.py robots:=towbot
```

## 크기

아직 정하지 않았습니다. 현재는 길이 x 폭 x 높이가 2.2 x 0.8 x 0.5m인 박스 모델이 들어 있습니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 1을 받으면 2번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 인계 구역에 후진으로 들어가면 2를 보냄 |
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 3을 받으면 4번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 작업 구역에 도착하면 4를 보냄 |
| `/towbot/scan` | 발행 | `sensor_msgs/msg/LaserScan` | 앞에 단 라이다 값 |

## 외부 코드와 모델

아직 없습니다. 추가하면 링크와 라이선스를 적어 주세요.
시험 줄 1
시험 줄 2
