# LeRobot_SO101 (SO-101)

SO-101은 AI Vision 기반의 자율이동형 로봇팔로, 주문 정보에 따라 소형 부품을 인식하고 파지하여 작업대에 전달하는 5단계 공정을 담당합니다.

## 실행

```bash
ros2 launch warehouse all.launch.py robots:=lerobot_so101
```

## 크기

길이 x 폭 x 높이가 0.4 x 0.5 x 0.7m입니다.

## 토픽

| 이름 | 방향 | 타입 | 내용 |
|---|---|---|---|
| `/step_done` | 구독 | `std_msgs/msg/Int32` | 4를 받으면 5번 작업을 시작함 |
| `/step_done` | 발행 | `std_msgs/msg/Int32` | 부품을 작업대에 놓으면 5를 보냄 |

## 외부 코드와 모델

아직 없습니다. 추가하면 링크와 라이선스를 적어 주세요.
