# LeRobot_SO101 (SO-101)

부품을 알아보고 골라서 작업대에 놓는 바퀴 달린 로봇팔입니다.

## 켜기

```bash
ros2 launch warehouse all.launch.py robots:=lerobot_so101
```

## 크기

앞뒤 x 좌우 x 높이가 0.4 x 0.5 x 0.7m입니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 4가 오면 5번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 5: 부품을 작업대에 놓음 |

## 가져온 코드와 모델

아직 없습니다. 가져오면 링크와 라이선스를 적습니다.
