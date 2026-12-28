# Wall_E (월-E)

라벨 상자를 두 팔로 들어 섹션에 쌓는 로봇입니다.

## 켜기

```bash
ros2 launch warehouse all.launch.py robots:=wall_e
```

## 크기

앞뒤 x 좌우 x 높이가 0.6 x 0.61 x 1.46m입니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 받음 | `std_msgs/msg/Int32` | 7이 오면 8번을 시작함 |
| `/step_done` | 보냄 | `std_msgs/msg/Int32` | 8: 상자를 2번 섹션에 쌓음 |

## 가져온 코드와 모델

아직 없습니다. 가져오면 링크와 라이선스를 적습니다.
