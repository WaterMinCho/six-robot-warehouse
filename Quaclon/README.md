# Quaclon (쿼클론)

네 발로 상자를 집고 재고를 확인하는 드론입니다.

## 실행

```bash
ros2 launch warehouse all.launch.py robots:=quaclon
```

## 크기

길이 x 폭 x 높이가 0.85 x 0.85 x 0.48m입니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 0을 받으면 1번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 부품 팔레트를 찾으면 1을 보냄 |
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 5를 받으면 6번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 모자란 부품 상자를 가져오면 6을 보냄 |
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 8을 받으면 9번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 쌓인 상자를 확인하면 9를 보냄 |

## 외부 코드와 모델

아직 없습니다. 추가하면 링크와 라이선스를 적어 주세요.

시험: 예시 이름을 그대로 쓰고 Quaclon 파일을 고침.
