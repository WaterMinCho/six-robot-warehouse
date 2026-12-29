# ForkLift (지게차)

선반에서 팔레트를 내려 트레일러에 싣는 지게차입니다.

## 실행

```bash
ros2 launch warehouse all.launch.py robots:=forklift
```

## 크기

아직 정하지 않았습니다. 지금은 길이 x 폭 x 높이가 1.5 x 0.8 x 1.6m인 박스 모델이 들어 있습니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 2를 받으면 3번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 팔레트를 트레일러에 싣고 포크를 빼면 3을 보냄 |

## 외부 코드와 모델

아직 없습니다. 추가하면 링크와 라이선스를 적어 주세요.
지게차 시험
