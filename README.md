# six-robot-warehouse

로봇 여섯 대가 창고 월드 하나에서 주문 한 건을 이어서 처리하는 ROS 2 시뮬레이션 프로젝트입니다. ROS 2 Jazzy와 Gazebo Harmonic을 사용합니다.

![창고 배치와 주문 한 건의 아홉 단계](docs/layout.png)

## 로봇

| 폴더 | 패키지 이름 | 하는 일 | 담당 단계 |
|---|---|---|---|
| [Quaclon](Quaclon) | `quaclon` | 네 발로 상자를 집고 재고를 확인하는 드론 | 1, 6, 9 |
| [TowBot](TowBot) | `towbot` | 트레일러로 팔레트를 옮기는 견인차 | 2, 4 |
| [ForkLift](ForkLift) | `forklift` | 선반에서 팔레트를 내려 트레일러에 싣는 지게차 | 3 |
| [LeRobot_SO101](LeRobot_SO101) | `lerobot_so101` | 부품을 인식하고 골라서 작업대에 놓는 바퀴 달린 로봇팔 | 5 |
| [M0609](M0609) | `m0609` | 부품을 체결하고 완성품을 A 라벨 상자에 담는 로봇팔(체결은 MuJoCo에서 시뮬레이션) | 7 |
| [Wall_E](Wall_E) | `wall_e` | 라벨 상자를 두 팔로 들어 섹션에 쌓는 로봇 | 8 |

지금은 크기만 맞춘 박스 모델이 들어 있습니다. 본인 폴더의 `urdf/robot.urdf.xacro`를 실제 로봇 모델로 바꿔 주세요. 방법은 [로봇 모델 추가하기](docs/robot-files.md)에 있습니다.

## 설치와 실행

Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic에서 실행합니다.

```bash
mkdir -p ~/warehouse_ws/src
cd ~/warehouse_ws/src
git clone https://github.com/WaterMinCho/six-robot-warehouse.git
```

빌드하고 실행하세요. 코드를 수정한 뒤에도 똑같이 하면 됩니다.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/warehouse_ws
rosdep install --from-paths src -iy
colcon build
source install/setup.bash
ros2 launch warehouse all.launch.py
```

- `rosdep install`은 다른 로봇이 새로 쓰기 시작한 패키지까지 설치합니다. `rosdep`을 처음 쓰는 PC에서는 `sudo apt install python3-rosdep`, `sudo rosdep init`, `rosdep update`를 먼저 실행하세요.
- 처음에는 건물과 선반 모델(약 49MB)을 다운로드하느라 창이 늦게 뜹니다.
- 일부 로봇만 실행하려면 명령어 끝에 `robots:=towbot,forklift`처럼 적으세요. `robots:=none`이면 월드만 실행됩니다.
- launch나 URDF에 오류가 있는 로봇은 제외되고 나머지만 실행됩니다. 로봇이 안 보이면 터미널 로그에서 `실행에서 제외`를 검색해 보세요.

노드 하나만 따로 실행할 때는 네임스페이스와 시뮬레이션 시간을 직접 넣어 주세요.

```bash
ros2 run towbot 실행파일_이름 --ros-args -r __ns:=/towbot -p use_sim_time:=true
```

## 토픽 규칙

- 토픽 이름은 `/towbot/cmd_vel`처럼 소문자 로봇 이름으로 시작합니다. 노드 코드에 `cmd_vel`이라고 적으면 launch가 앞에 로봇 이름을 붙입니다. Gazebo 플러그인의 `<topic>`에는 `/towbot/cmd_vel`이라고 직접 적어야 합니다.
- `/step_done`(`std_msgs/msg/Int32`)은 끝난 단계의 번호를 알리는 토픽입니다. 바로 앞 번호를 받으면 작업을 시작하고, 작업이 끝나서 다음 로봇이 움직여도 부딪히지 않을 때 본인 단계의 번호를 보내 주세요. 또봇은 1을 받으면 2번 작업을 하고 2를 보냅니다.
- `/step_done`은 여섯 대가 같이 쓰니 `/`까지 적어 주세요. `/`를 빼면 `/towbot/step_done`이 되어 다른 로봇이 받지 못합니다.
- 다른 로봇에게 위치를 보낼 때는 월드 원점(0, 0) 기준의 x, y를 미터 단위로 보내 주세요.

앞 단계 로봇이 없어도 번호를 직접 보내서 테스트할 수 있습니다. 본인 노드를 먼저 실행하고, 새 터미널에서 앞 번호를 보내세요. 0을 보내면 첫 단계가 시작됩니다.

```bash
ros2 topic pub --once /step_done std_msgs/msg/Int32 "{data: 2}"
```

앞 로봇이 옮겼어야 할 물건은 아래 명령어로 옮겨 놓으세요. 이름은 `pallet_1`, `pallet_2`, `parts_box_1`, `label_box_a`, `label_box_b`, `label_box_c`이고, z에는 물건을 놓을 바닥의 높이를 적습니다.

```bash
gz service -s /world/warehouse/set_pose --req 'name: "pallet_2", position: {x: 5.0, y: 0.0, z: 0.3}' --timeout 5000
```

## 위치

월드 좌표이고 단위는 미터입니다. 로봇의 시작 위치는 [all.launch.py](common/warehouse/launch/all.launch.py)에 있습니다.

| 구역 | 가운데 (x, y) | 크기 (x, y) |
|---|---|---|
| 인계 구역 | (10.1, -4.4) | 3.4 x 4.4 |
| 작업 구역 | (2.7, 3.9) | 5.8 x 6.0 |
| 1번, 2번, 3번 섹션 | (-1.8, 15.1), (1.6, 15.1), (5.0, 15.1) | 2.8 x 3.0 |
| 충전 패드 | (-12.5, -1.1) | 1.2 x 1.2 |

| 물건 | 놓인 곳 (x, y, 바닥 높이) |
|---|---|
| 팔레트 | 선반 바닥 칸 (14.0, -12.24, 0), 선반 1층 칸 (14.0, -10.0, 1.04) |
| 부품 상자 | 선반 맨 위 (14.0, -8.88, 2.08) |
| 작업대 | (2.4, 5.2, 0) |
| A, B, C 라벨 상자 | (0.85, 5.2, 0.30), (0.85, 4.2, 0.30), (0.85, 6.2, 0.30) |

## 공용 모델

크기는 깊이 x 폭 x 높이이고, 깊이는 로봇이 다가가는 방향의 길이입니다.

| 모델 | 크기(m) | 무게 |
|---|---|---|
| `label_box_a`, `label_box_b`, `label_box_c` | 0.30 x 0.40 x 0.30 | 2kg |
| `parts_box` | 0.30 x 0.40 x 0.12 | 1kg |
| `pallet` | 0.60 x 0.80 x 0.144 | 10kg |
| `rack` | 0.70 x 1.12 x 2.08 | 고정 |
| `workbench` | 0.80 x 1.20 x 0.45 | 고정 |

`rack` 한 칸의 내부 크기는 깊이 0.70m, 폭 1.00m, 높이 1.00m입니다. 지게차 포크는 팔레트의 앞이나 뒤에서 넣습니다. 포크 구멍은 두 개이고, 하나의 크기는 폭 0.25m, 높이 0.10m입니다.

`common` 폴더(월드, 공용 모델, 통합 launch)는 @WaterMinCho가 관리합니다. 수정할 것이 있으면 요청해 주세요.

## PR 올리는 방법

본인 폴더만 수정하고, 작업마다 브랜치를 새로 만들어 주세요. 아래는 지게차에 포크 관절을 추가하는 예시입니다.

```bash
cd ~/warehouse_ws/src/six-robot-warehouse
git switch main
git pull
git switch -c forklift/fork-joint

# 수정하고 실행해 본 다음
git add ForkLift
git commit -m "포크 관절 추가"
git push -u origin forklift/fork-joint
```

- 저장소 첫 화면에서 `Compare & pull request`를 누르고, 제목은 `forklift: 포크 관절 추가`처럼 적어 주세요.
- 리뷰어 두 명이 승인하고 `기본 검사`를 통과하면 `main`에 자동으로 머지됩니다.
- `기본 검사`는 빌드, launch, URDF 오류와 50MB가 넘는 파일을 확인합니다. 빨간 X가 뜨면 눌러서 이유를 확인하고, 고쳐서 같은 브랜치에 push하세요.
- 브랜치나 PR에 고칠 곳이 있으면 `PR 확인`이 댓글로 알려 줍니다. 머지를 막지는 않습니다.

처음 한 번은 GitHub에 로그인하고 커밋에 넣을 이름과 메일을 설정하세요. 커밋에 넣은 메일은 공개되므로, GitHub의 Settings → Emails에서 `Keep my email addresses private`를 켜 두세요. 아래 명령어는 본인 아이디와 GitHub가 주는 noreply 주소를 넣습니다. 마지막 줄을 실행해 두면 `main`에서 바로 커밋하는 실수를 막아 줍니다.

```bash
sudo apt install gh
gh auth login -h github.com -p https -w
git config user.name "$(gh api user --jq .login)"
git config user.email "$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"')"
git config core.hooksPath .githooks
```

## 출처와 라이선스

코드는 Apache-2.0 라이선스입니다. 월드는 [Nav2의 warehouse.sdf](https://github.com/ros-navigation/nav2_minimal_turtlebot_simulation/blob/jazzy/nav2_minimal_tb4_sim/worlds/warehouse.sdf)(Apache-2.0)에 공용 모델을 추가해서 만들었습니다.

건물, 선반, 의자, 사람 모델은 실행할 때 [Gazebo Fuel](https://app.gazebosim.org/fuel)에서 다운로드합니다. 건물과 큰 선반은 CC BY-NC-ND 4.0이라서 수정한 파일을 올리면 안 됩니다. 작은 선반은 CC BY-NC 4.0, 의자 두 종류와 통화하는 사람은 CC BY 4.0, 나머지는 CC0입니다.

외부 코드나 모델을 사용했다면 본인 폴더의 README에 출처와 라이선스를 적어 주세요.
