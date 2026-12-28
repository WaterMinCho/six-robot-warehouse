# six-robot-warehouse

창고 월드 하나에서 로봇 여섯 대가 주문 한 건을 이어서 처리하는 ROS 2 프로젝트입니다. ROS 2 Jazzy와 Gazebo Harmonic을 씁니다.

![창고 배치와 주문 한 건의 아홉 단계](docs/layout.png)

## 로봇

| 폴더 | 패키지 이름 | 하는 일 | 맡은 번호 |
|---|---|---|---|
| [Quaclon](Quaclon) | `quaclon` | 네 발로 상자를 집고 재고를 확인하는 드론 | 1, 6, 9 |
| [TowBot](TowBot) | `towbot` | 트레일러를 달고 팔레트를 옮기는 견인차 | 2, 4 |
| [ForkLift](ForkLift) | `forklift` | 선반에서 팔레트를 내려 트레일러에 싣는 지게차 | 3 |
| [LeRobot_SO101](LeRobot_SO101) | `lerobot_so101` | 부품을 알아보고 골라서 작업대에 놓는 바퀴 달린 로봇팔 | 5 |
| [M0609](M0609) | `m0609` | 부품을 체결하고 완성품을 A 라벨 상자에 담는 로봇팔(체결은 MuJoCo에서 함) | 7 |
| [Wall_E](Wall_E) | `wall_e` | 라벨 상자를 두 팔로 들어 섹션에 쌓는 로봇 | 8 |

지금은 로봇마다 크기만 맞춘 상자가 서 있습니다. 각자 자기 폴더의 `urdf/robot.urdf.xacro`를 자기 로봇으로 바꿉니다. 메시 경로와 Gazebo 플러그인을 적는 방법은 [로봇 파일을 넣을 때](docs/robot-files.md)에 있습니다.

## 받아서 켜기

ROS 2 Jazzy를 설치한 우분투 24.04에서 합니다. 필요한 패키지를 설치하고 저장소를 받습니다.

```bash
sudo apt install ros-dev-tools ros-jazzy-ros-gz ros-jazzy-xacro ros-jazzy-robot-state-publisher
mkdir -p ~/warehouse_ws/src
cd ~/warehouse_ws/src
git clone https://github.com/WaterMinCho/six-robot-warehouse.git
```

빌드하고 켭니다.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/warehouse_ws
colcon build
source install/setup.bash
ros2 launch warehouse all.launch.py
```

처음 켤 때는 Gazebo가 건물과 선반 모델 약 49MB를 인터넷에서 받느라 창이 늦게 뜹니다. 터미널에 `Requesting list of world names.`가 되풀이되면 아직 받는 중입니다.

로봇 한 대의 launch나 URDF를 읽지 못하면 그 로봇만 빼고 켭니다. 안 보이는 로봇이 있으면 터미널에서 `빼고 켭니다`를 찾습니다. 무엇을 읽지 못했는지 그 윗줄에 나옵니다.

파일을 고친 뒤에는 내 패키지만 다시 빌드합니다. 빌드하지 않고 터미널만 새로 열었으면 `source ~/warehouse_ws/install/setup.bash`부터 합니다.

```bash
cd ~/warehouse_ws
colcon build --packages-select towbot
source install/setup.bash
```

몇 대만 켤 때는 패키지 이름을 적습니다. `robots:=none`은 월드만 켭니다.

```bash
ros2 launch warehouse all.launch.py robots:=towbot,forklift
```

노드 하나를 다른 터미널에서 따로 켤 때는 로봇 이름과 시뮬레이션 시간을 직접 적습니다. launch로 켤 때는 자동으로 들어가는 값입니다.

```bash
ros2 run towbot 노드_이름 --ros-args -r __ns:=/towbot -p use_sim_time:=true
```

## 로봇끼리 지키는 약속

- 토픽 이름은 소문자 로봇 이름으로 시작합니다. 예를 들어 또봇의 속도 명령은 `/towbot/cmd_vel`입니다. Gazebo 플러그인의 `<topic>`에도 같은 이름을 적습니다. 여섯 대가 같이 쓰는 `/step_done`만 예외입니다.
- `/step_done`(`std_msgs/msg/Int32`)에 바로 앞 번호가 오면 내 로봇이 움직입니다. 내 일이 끝나면 같은 토픽에 내 번호를 보냅니다. 처음에는 터미널에서 0을 보냅니다. 0이 오면 쿼클론이 1번을 시작합니다.
- 노드 코드에서 내 로봇만 쓰는 토픽은 앞에 `/`를 빼고 `cmd_vel`로 적습니다. 켤 때 launch가 로봇 이름을 붙여 `/towbot/cmd_vel`로 바꿉니다. `/step_done`은 `/`까지 적습니다. `/`를 빼면 이름이 `/towbot/step_done`으로 바뀌어 다른 로봇이 받지 못합니다.
- 다른 로봇에게 위치를 알릴 때는 월드 원점(0, 0)을 기준으로 한 x, y를 미터로 보냅니다.

앞 로봇이 아직 없으면 내 로봇만 켜 두고 터미널에서 앞 번호를 보냅니다. 아래 명령은 2번이 끝났다고 알려서 3번 지게차를 움직이게 합니다.

```bash
ros2 topic pub --once /step_done std_msgs/msg/Int32 "{data: 2}"
```

`/step_done`을 받는 노드가 없으면 `Waiting for at least 1 matching subscription(s)...`만 나오고 보내지 않습니다. Ctrl+C로 끄고 내 노드를 먼저 켭니다. 로봇 두 대가 번호를 받을 때는 `--once` 뒤에 `-w 2`를 적습니다. 적지 않으면 늦게 연결된 로봇이 번호를 못 받을 때가 있습니다.

## 공용 물건

크기는 앞뒤 x 좌우 x 높이이고, 앞뒤는 로봇이 다가가는 방향입니다.

| 모델 | 크기(m) | 무게 | 놓인 자리 |
|---|---|---|---|
| `label_box_a`, `label_box_b`, `label_box_c` | 0.30 x 0.40 x 0.30 | 2kg | 작업 구역 서쪽의 받침대(높이 0.30m) 위 |
| `parts_box` | 0.30 x 0.40 x 0.12 | 1kg | 선반 맨 위(높이 2.08m) |
| `pallet` | 0.60 x 0.80 x 0.144 | 10kg | 선반 바닥 칸과 1층 칸(높이 1.04m) |
| `rack` | 0.70 x 1.12 x 2.08 | 고정 | 한 칸의 안쪽은 폭 1.00, 깊이 0.70, 높이 1.00 |
| `workbench` | 0.80 x 1.20 x 0.45 | 고정 | 작업 구역 |

팔레트는 앞뒤 방향으로 포크가 들어갑니다. 구멍은 두 개이고 하나가 폭 0.25m, 높이 0.10m입니다.

`common` 폴더(월드, 공용 물건, 여섯 대를 같이 켜는 launch)는 @WaterMinCho가 관리합니다. 바꿀 것이 있으면 요청해 주세요.

## 올리는 방법

지게차의 포크 관절을 더할 때를 예로 적었습니다.

1. `main`을 새로 받고, 거기서 브랜치를 만듭니다. 이름은 `로봇 이름/하는 일`로 적고, 띄어쓰기는 `-`로 잇습니다.

   ```bash
   cd ~/warehouse_ws/src/six-robot-warehouse
   git switch main
   git pull
   git switch -c forklift/fork-joint
   ```

2. 자기 폴더만 고치고, 켜 본 다음 올립니다. 커밋 메시지는 편하게 적습니다.

   ```bash
   git add ForkLift
   git commit -m "포크 관절 추가"
   git push -u origin forklift/fork-joint
   ```

3. 저장소 첫 화면에 나오는 `Compare & pull request`를 눌러 PR을 만듭니다. 제목은 `forklift: 포크 관절 추가`처럼 로봇 이름과 한 일을 적습니다. 합칠 때 커밋이 하나로 묶여서 `main`에는 이 제목만 남습니다.
4. 지정된 리뷰어 두 명이 24시간 안에 봅니다. 두 명이 승인하고 `기본 검사`를 통과하면 `main`에 자동으로 합쳐집니다. 그 전에 더 고칠 것이 있으면 같은 브랜치에 올립니다.

`기본 검사`는 빌드가 되는지, launch와 URDF가 읽히는지, 충돌 표시나 50MB가 넘는 파일이 들어 있는지 봅니다. 빨간 X가 뜨면 PR의 `Files changed`에서 어느 줄이 문제인지 볼 수 있습니다.

터미널에서 push할 때는 GitHub 비밀번호 대신 personal access token을 적어야 합니다. VS Code에서 올리면 로그인 창이 나옵니다.

## 출처와 라이선스

이 저장소의 코드는 Apache-2.0입니다. 누구나 가져다 고쳐 쓸 수 있습니다. 월드는 [Nav2의 warehouse.sdf](https://github.com/ros-navigation/nav2_minimal_turtlebot_simulation/blob/jazzy/nav2_minimal_tb4_sim/worlds/warehouse.sdf)(Apache-2.0)에 공용 물건을 더해서 만들었습니다.

건물, 선반, 의자, 사람 모델은 저장소에 없습니다. 켤 때 [Gazebo Fuel](https://app.gazebosim.org/fuel)에서 받습니다. 건물과 큰 선반은 CC BY-NC-ND 4.0이라서 고친 파일을 올리면 안 됩니다. 작은 선반은 CC BY-NC 4.0, 의자 두 종류와 통화하는 사람은 CC BY 4.0, 나머지는 CC0입니다.

로봇마다 가져온 코드와 모델은 그 폴더의 README에 적습니다.
