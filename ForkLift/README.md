# ForkLift (지게차)

선반에서 팔레트를 내려 트레일러에 싣는 지게차입니다.

## 켜기

```bash
ros2 launch warehouse all.launch.py robots:=forklift
```

## 크기

아직 정하지 않았습니다. 지금은 앞뒤 x 좌우 x 높이가 1.5 x 0.8 x 1.6m인 상자가 대신 서 있습니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 2가 오면 3번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 3: 팔레트를 트레일러에 실음 |

## 가져온 코드와 모델

아직 없습니다. 가져오면 링크와 라이선스를 적습니다.
