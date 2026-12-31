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

## PBench RGB 카메라

팀 launch로 생성하면 RGB 센서 3대가 함께 올라옵니다. 기존 주행 초기 자세와 그리퍼 좌표계는 유지합니다. 아래 토픽은 구독할 때 ROS로 전달되며 주기는 시뮬레이션 시간 기준 최대 30 Hz입니다.

| 카메라 | 이미지 토픽 | 수직 시야각 |
|---|---|---|
| 손목 | /lerobot_so101/camera/wrist/image_raw | 90° |
| 좌측 후방 | /lerobot_so101/camera/left_rear/image_raw | 52.5° |
| 우측 후방 | /lerobot_so101/camera/right_rear/image_raw | 52.5° |

각 image_raw는 640 × 480 sensor_msgs/msg/Image이고 같은 경로의 camera_info는 sensor_msgs/msg/CameraInfo입니다. optical_frame의 +Z는 전방, +X는 영상 오른쪽, +Y는 아래입니다. 별도 터미널에서 ROS 환경을 불러온 뒤 아래 명령으로 확인할 수 있습니다.

```bash
ros2 run rqt_image_view rqt_image_view /lerobot_so101/camera/wrist/image_raw
ros2 topic hz /lerobot_so101/camera/left_rear/image_raw
```

손목 센서는 gripper_link 기준 (0, 0.060, -0.025) m에 있고 MuJoCo의 X축 회전 -20°와 근거리 절단면 22 mm를 적용했습니다. 좌우 센서는 0.65 m 거리에서 아래로 43.5°, 중앙으로 26° 기울어집니다. 논문의 고정식 작업 공간을 이동형 로봇에 적용하기 위해 후방 가상 카메라는 arm_base_link를 따라갑니다. 작업대가 팔 베이스와 같은 높이일 때의 상대 구도를 기준으로 합니다. 공용 작업대는 실제로 베이스보다 35.1 mm 높습니다. 카메라에 별도의 충돌 형상과 질량은 추가하지 않았습니다.

## 카메라 물체 인식 (Perception)

창고를 실행한 뒤 별도 터미널에서 인식 노드를 실행합니다. 창고 실행 명령은 그대로입니다. 인식 노드는 카메라 영상만 처리하고 로봇 제어 명령이나 `/step_done`을 보내지 않습니다.

기본 `hybrid`는 [Ultralytics YOLOE](https://docs.ultralytics.com/models/yoloe/)의 시각 프롬프트와 OpenCV 색상·윤곽 검사를 함께 사용합니다. [Ultralytics 라이선스](https://www.ultralytics.com/license)는 AGPL-3.0 및 Enterprise 방식입니다. 아래는 Ubuntu 24.04와 Python 3.12에서 CPU 추론을 준비하는 방법입니다. 가중치는 로컬에만 두며 노드가 시작할 때 SHA-256을 확인합니다.

```bash
sudo apt install python3-venv curl
D="$HOME/.local/share/lerobot_so101"
mkdir -p "$D/models"
python3 -m venv --system-site-packages "$D/venv"
"$D/venv/bin/python" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.1+cpu torchvision==0.22.1+cpu
"$D/venv/bin/python" -m pip install numpy==1.26.4 opencv-python==4.10.0.84 ultralytics==8.4.268
curl -fL https://github.com/ultralytics/assets/releases/download/v8.3.0/yoloe-11s-seg.pt -o "$D/models/yoloe-11s-seg.pt"
```

```bash
source ~/warehouse_ws/install/setup.bash
ros2 launch lerobot_so101 perception.launch.py
```

다른 터미널에서 같은 환경을 불러온 뒤 `ros2 run rqt_image_view rqt_image_view /lerobot_so101/perception/wrist/debug_image`로 확인합니다. 인식 노드만 종료해도 Gazebo는 유지됩니다.

- [기본 설정](lerobot_so101/config/perception/default.yaml)을 복사해 `cameras`와 `backend`를 정하고 launch에 `config:=/절대경로/설정.yaml`을 전달할 수 있습니다. `yoloe`는 모델만 사용하며 `hsv`는 위 가상환경과 가중치 없이 색상·윤곽 검사만 실행합니다.
- `wrist`, `left_rear`, `right_rear`의 image_raw와 camera_info를 구독합니다. 지연 시 각 카메라의 최신 대기 프레임만 유지합니다. 출력은 `/lerobot_so101/perception/{camera}/detections` (vision_msgs/msg/Detection2DArray)와 `debug_image` (sensor_msgs/msg/Image)입니다. 원본 시각과 광학 프레임을 유지하며 검출이 없으면 빈 배열을 보냅니다.
- 기본 모드는 녹색 큐브, 파란 핀, 아이보리 커넥터, 빨간 기어 모형에 맞춰져 있습니다. 공용 월드에 모형을 추가하지 않습니다. [참조 이미지](lerobot_so101/config/perception/visual/atlas.png)는 해당 모형의 예시를 모은 추론 입력입니다. 실제 부품이나 다른 색상에서의 성능은 검증하지 않았습니다.
- 색상 후보와 같은 클래스의 모델 박스가 IoU 0.5 이상이면 좌표를 혼합합니다. 디버그 표시의 `conf`는 모델 점수, `fill`은 색 영역 점유율, `fit`은 가림 보정 일치도입니다. ROS의 score는 이 중 해당 값이며 일괄적인 분류 확률로 사용할 수 없습니다.

## 5단계 인계

5단계 작업 로직은 추후 구현합니다. 공용 /step_done (std_msgs/msg/Int32)에서 4를 받으면 시작하고, 부품 배치와 작업 영역 이탈을 확인한 뒤 5를 발행할 계획입니다. 이 버전은 완료 신호를 보내지 않습니다.

## 외부 코드와 모델

[TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100/tree/main/Simulation/SO101)의 so101_new_calib.urdf 및 assets의 STL 13개를 사용했습니다. Apache-2.0 라이선스 전문은 lerobot_so101/meshes/LICENSE에 있습니다. 원본의 팔 관절 축, 원점과 STL을 유지했습니다. 팔 베이스 이름과 메시 경로, 색상, 감쇠를 조정하고 기존 transmission과 빈 도구 프레임의 미소 관성값을 제거했습니다. 이동 플랫폼, 받침대, Gazebo 플러그인과 ROS 브리지를 추가했습니다.

[PrototypeBench 논문 표 D1](https://arxiv.org/html/2612.13404v1)과 [PBench-VLA-Sim](https://github.com/PBench-Team/PBench-VLA-Sim) 프로젝트의 [카메라 설정](https://github.com/PBench-Team/PBench-VLA-Sim/blob/main/tasks/common/scene_base.py), [SO-101 명령 범위와 TCP](https://github.com/PBench-Team/PBench-VLA-Sim/blob/main/tasks/assets/robotstudio_so101/so101.xml)를 참고했습니다. 원본 코드와 모델은 Apache-2.0입니다.
