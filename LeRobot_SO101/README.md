# LeRobot_SO101 (SO-101)

SO-101은 AI Vision 기반의 자율이동형 로봇팔로, 주문 정보에 따라 소형 부품을 인식하고 파지하여 작업대에 전달하는 5단계 공정을 담당합니다.

## 실행

저장소를 빌드하고 작업 공간의 `install/setup.bash`를 불러온 뒤 팀 전체는 `ros2 launch warehouse all.launch.py`로 실행합니다. SO-101만 띄울 때는 아래 명령을 사용합니다.

```bash
ros2 launch warehouse all.launch.py robots:=lerobot_so101
```

공용 launch는 이 패키지의 `launch/robot.launch.py`를 호출합니다. Gazebo Harmonic에서 SO-101을 생성하거나 월드를 초기화할 때 `lerobot_so101.spawn_pose`가 Xacro에 지정된 6개 관절의 초기 목표 각도를 한 번에 설정합니다. 이후에는 기존 위치 제어기가 명령을 받습니다. 콘솔에 `SO-101 초기 관절 6개 설정 완료`가 출력되는지 확인하세요.

### 화면 표시 문제를 진단할 때만 GUI를 늦게 열기

본인이 실행한 기존 Gazebo를 종료한 뒤 아래 명령 중 하나를 실행합니다. 첫 줄은 SO-101 단독 실행이고 두 번째 줄은 6대 통합 실행입니다.

```bash
ros2 launch lerobot_so101 warehouse.launch.py
ros2 launch lerobot_so101 warehouse.launch.py robots:=all
```

두 명령 모두 공용 `all.launch.py`로 창고 서버 하나를 먼저 시작합니다. Gazebo의 `/lerobot_so101/joint_states`에서 6개 관절이 Xacro 초기 목표와 각각 0.05 rad 미만으로 차이 나는지 2회 연속 확인한 뒤 GUI를 엽니다. GUI가 열릴 때까지 팔에 명령을 보내지 마세요. 약 75초 안에 초기 자세를 확인하지 못하면 GUI가 열리지 않습니다.

시뮬레이션을 종료할 때는 실행한 터미널에서 `Ctrl+C`를 누르세요. GUI만 닫거나 초기 자세 확인이 시간 초과되면 서버와 ROS 노드는 계속 실행됩니다.

공용 launch를 직접 호출할 때도 아래처럼 같은 동작을 선택할 수 있습니다. 옵션이 없으면 기존 실행 방식을 유지합니다.

```bash
ros2 launch warehouse all.launch.py robots:=lerobot_so101 gz_flags:="-s -r" so101_gui:=true
```

GUI 기본 렌더러는 `ogre2`입니다. 화면 문제를 진단할 때는 명령 끝에 `so101_engine:=ogre`를 추가할 수 있습니다. 이 렌더러로 종료할 때 GUI 충돌이 관찰된 적이 있습니다.

## 모델

- 주행 목표 자세에서 길이 0.400 m, 폭 0.500 m, 높이 약 0.675 m입니다. 팔이 펴지면 이 범위를 벗어납니다. 팔을 움직이기 전에 전방에 여유 공간을 두세요.
- 차륜 반지름 0.080 m, 중심 간격 0.440 m입니다. 앞뒤 지지부는 저마찰 구체로 단순화했습니다.
- 팔 좌표계 원점은 base_footprint 기준 (-0.046, 0, 0.4149) m입니다. 공용 작업대의 상판 높이는 0.45 m입니다.
- 바퀴와 받침대, 질량, 마찰, 위치 제어는 시뮬레이션 설계값입니다. 전면 표시등과 버튼은 외관 요소입니다.

## ROS 2 토픽

| 토픽 | 타입 | 역할 |
|---|---|---|
| /lerobot_so101/cmd_vel | geometry_msgs/msg/Twist | 차동구동 명령 |
| /lerobot_so101/odom | nav_msgs/msg/Odometry | 출발점 기준 위치 추정 |
| /lerobot_so101/tf | tf2_msgs/msg/TFMessage | odom에서 base_footprint로의 변환과 관절 변환 |
| /lerobot_so101/joint_states | sensor_msgs/msg/JointState | 관절 상태 |
| /lerobot_so101/arm/{joint}/cmd_pos | std_msgs/msg/Float64 | 관절별 목표 각도, rad |

| joint | 주행 목표 각도(rad) |
|---|---:|
| shoulder_pan | 0 |
| shoulder_lift | -0.8 |
| elbow_flex | 0.6 |
| wrist_flex | 1.35 |
| wrist_roll | 0 |
| gripper | 0.35 |

6개 cmd_pos 범위는 공식 모델의 actuator ctrlrange에 맞췄습니다. wrist_flex 상한에 float32 반올림 여유 0.0000001 rad를 포함합니다. wrist_roll과 gripper의 명령 범위는 MuJoCo의 기계적 제한과 다릅니다. PBench의 gripperframe은 pbench_tcp로 추가했습니다. 기존 gripper_frame_link와 구분하세요. 연성 관절, 하중에 따른 서보 처짐과 힘 제어는 재현하지 않으므로 기록된 손끝 궤적과 실제 파지는 별도로 확인해야 합니다.

## 5단계 인계

5단계 작업 로직은 추후 구현합니다. 공용 /step_done (std_msgs/msg/Int32)에서 4를 받으면 시작하고, 부품 배치와 작업 영역 이탈을 확인한 뒤 5를 발행할 계획입니다. 이 버전은 완료 신호를 보내지 않습니다.

## 외부 코드와 모델

[TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100/tree/main/Simulation/SO101)의 so101_new_calib.urdf 및 assets의 STL 13개를 사용했습니다. Apache-2.0 라이선스 전문은 lerobot_so101/meshes/LICENSE에 있습니다. 원본의 팔 관절 축, 원점과 STL을 유지했습니다. 팔 베이스 이름과 메시 경로, 색상, 감쇠를 조정하고 기존 transmission과 빈 도구 프레임의 미소 관성값을 제거했습니다. 이동 플랫폼, 받침대, Gazebo 플러그인과 ROS 브리지를 추가했습니다.

[PBench-VLA-Sim](https://github.com/PBench-Team/PBench-VLA-Sim) 프로젝트의 [SO-101 명령 범위와 TCP](https://github.com/PBench-Team/PBench-VLA-Sim/blob/main/tasks/assets/robotstudio_so101/so101.xml)를 참고했습니다. 원본 코드와 모델은 Apache-2.0입니다.
