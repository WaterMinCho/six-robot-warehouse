# Wall_E (월-E)

라벨 상자를 두 팔로 들어 섹션에 쌓는 로봇입니다.

## 실행

```bash
ros2 launch warehouse all.launch.py robots:=wall_e
```

## 크기

길이 x 폭 x 높이가 0.6 x 0.61 x 1.46m입니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 7을 받으면 8번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 상자를 2번 섹션에 쌓으면 8을 보냄 |

## 외부 코드와 모델

아직 없습니다. 추가하면 링크와 라이선스를 적어 주세요.
