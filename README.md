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

지금은 로봇 자리에 크기만 맞춘 박스 모델이 들어 있습니다. 본인 폴더의 `urdf/robot.urdf.xacro`를 실제 로봇 모델로 바꿔 주세요. 메시 경로와 Gazebo 플러그인을 설정하는 방법은 [로봇 모델 추가하기](docs/robot-files.md)에 정리했습니다.

## 설치와 실행

Ubuntu 24.04에 ROS 2 Jazzy가 설치돼 있어야 합니다. 먼저 필요한 패키지를 설치하고 저장소를 clone하세요.

```bash
sudo apt install ros-dev-tools ros-jazzy-ros-gz ros-jazzy-xacro ros-jazzy-robot-state-publisher
mkdir -p ~/warehouse_ws/src
cd ~/warehouse_ws/src
git clone https://github.com/WaterMinCho/six-robot-warehouse.git
```

그다음 빌드하고 실행하세요.

```bash
source /opt/ros/jazzy/setup.bash
cd ~/warehouse_ws
colcon build
source install/setup.bash
ros2 launch warehouse all.launch.py
```

처음 실행하면 Gazebo가 건물과 선반 모델(약 49MB)을 다운로드하느라 창이 늦게 뜹니다. 터미널에 `Requesting list of world names.`가 계속 출력되면 아직 다운로드 중이니 기다려 주세요.

launch 파일이나 URDF에 오류가 있는 로봇은 제외되고, 나머지 로봇만 실행됩니다. 로봇이 안 보이면 터미널 로그에서 `실행에서 제외`를 검색해 보세요. 어떤 로봇이 무슨 오류로 제외됐는지 나옵니다.

코드를 수정한 뒤에는 실행 중인 launch를 Ctrl+C로 종료하고, 본인 패키지만 다시 빌드하면 됩니다. 아래 `towbot` 자리에 본인 패키지 이름을 넣으세요.

```bash
cd ~/warehouse_ws
colcon build --packages-select towbot
source install/setup.bash
```

빌드는 이미 했고 터미널만 새로 열었다면 `source ~/warehouse_ws/install/setup.bash`를 먼저 실행하세요.

일부 로봇만 실행하려면 `robots`에 패키지 이름을 쉼표로 구분해서 넣으세요. `robots:=none`을 넣으면 로봇 없이 월드만 실행됩니다.

```bash
ros2 launch warehouse all.launch.py robots:=towbot,forklift
```

launch로 실행하면 네임스페이스와 시뮬레이션 시간이 자동으로 설정됩니다. 노드 하나만 따로 실행할 때는 두 값을 직접 넣어 주세요. 두 번 나오는 `towbot`은 모두 본인 패키지 이름으로 바꾸면 됩니다.

```bash
ros2 run towbot 실행파일_이름 --ros-args -r __ns:=/towbot -p use_sim_time:=true
```

## 토픽 규칙

- 토픽 이름은 소문자 로봇 이름으로 시작합니다. 예를 들어 또봇의 속도 명령은 `/towbot/cmd_vel`입니다. Gazebo 플러그인의 `<topic>`에도 같은 이름을 적어 주세요. 여섯 대가 함께 쓰는 `/step_done`만 예외입니다.
- `/step_done`(`std_msgs/msg/Int32`)은 끝난 단계의 번호를 알리는 토픽입니다. 맡은 단계의 바로 앞 번호를 받으면 작업을 시작하고, 끝나면 그 단계의 번호를 보내도록 만들어 주세요. 또봇이라면 1을 받고 2번 작업을 시작해서, 끝나면 2를 보냅니다. 첫 단계는 터미널에서 0을 보내면 쿼클론이 시작합니다.
- 노드 코드에서 본인 로봇만 쓰는 토픽은 `/` 없이 `cmd_vel`처럼 적으세요. 실행할 때 launch가 로봇 이름을 붙여서 `/towbot/cmd_vel`이 됩니다. `/step_done`은 `/`까지 적어야 합니다. `/`를 빼면 `/towbot/step_done`이 되어 다른 로봇이 받지 못합니다.
- 다른 로봇에게 위치를 보낼 때는 월드 원점(0, 0) 기준의 x, y 좌표를 미터 단위로 보내 주세요.

앞 단계 로봇이 아직 없어도 테스트할 수 있습니다. 본인 로봇과 노드를 실행해 두고, 새 터미널에서 앞 번호를 보내면 됩니다. 아래 명령은 2번이 끝났다고 지게차에 알리는 예시입니다.

```bash
ros2 topic pub --once /step_done std_msgs/msg/Int32 "{data: 2}"
```

`/step_done`을 구독하는 노드가 없으면 `Waiting for at least 1 matching subscription(s)...`만 출력되고 메시지는 전송되지 않습니다. Ctrl+C로 종료하고 본인 노드를 먼저 실행하세요. 로봇 두 대가 같은 번호를 받아야 할 때는 `--once` 뒤에 `-w 2`를 넣어 주세요. 넣지 않으면 늦게 연결된 로봇이 번호를 놓칠 수 있습니다.

## 공용 모델

크기는 깊이 x 폭 x 높이 순서입니다. 깊이는 로봇이 다가가는 방향의 길이입니다.

| 모델 | 크기(m) | 무게 | 위치 |
|---|---|---|---|
| `label_box_a`, `label_box_b`, `label_box_c` | 0.30 x 0.40 x 0.30 | 2kg | 작업 구역 서쪽 받침대(높이 0.30m) 위 |
| `parts_box` | 0.30 x 0.40 x 0.12 | 1kg | 선반 맨 위(높이 2.08m) |
| `pallet` | 0.60 x 0.80 x 0.144 | 10kg | 선반 바닥 칸과 1층 칸(높이 1.04m) |
| `rack` | 0.70 x 1.12 x 2.08 | 고정 | 한 칸의 내부 크기는 깊이 0.70, 폭 1.00, 높이 1.00 |
| `workbench` | 0.80 x 1.20 x 0.45 | 고정 | 작업 구역 |

지게차 포크는 팔레트의 앞이나 뒤에서 넣습니다. 포크 구멍은 두 개이고, 하나의 크기는 폭 0.25m, 높이 0.10m입니다.

`common` 폴더(월드, 공용 모델, 통합 launch)는 @WaterMinCho가 관리합니다. 수정할 것이 있으면 요청해 주세요.

## PR 올리는 방법

지게차에 포크 관절을 추가하는 경우를 예로 들었습니다. 폴더와 브랜치 이름은 본인 것으로 바꿔 주세요.

1. `main`을 최신으로 업데이트한 뒤 브랜치를 만드세요. 브랜치 이름은 `로봇 이름/작업 내용`으로 지으세요. 영어 소문자로 쓰고, 띄어쓰기 대신 `-`를 넣으면 됩니다.

   ```bash
   cd ~/warehouse_ws/src/six-robot-warehouse
   git switch main
   git pull
   git switch -c forklift/fork-joint
   ```

2. 본인 폴더만 수정하고, 실행해 본 뒤 push하세요. 커밋 메시지는 자유롭게 써도 됩니다.

   ```bash
   git add ForkLift
   git commit -m "포크 관절 추가"
   git push -u origin forklift/fork-joint
   ```

3. 저장소 첫 화면에 뜨는 `Compare & pull request`를 눌러 PR을 만드세요. 제목에는 `forklift: 포크 관절 추가`처럼 로봇 이름과 작업 내용을 적어 주세요. 스쿼시 머지라서 `main`에는 PR 제목이 커밋 메시지로 남습니다.
4. 지정된 리뷰어 두 명이 24시간 안에 질문이나 의견을 남기거나 승인합니다. 두 명이 승인하고 `기본 검사`를 통과하면 `main`에 자동으로 머지됩니다. 머지되기 전에 더 고칠 것이 있으면 같은 브랜치에 push하면 됩니다.

`기본 검사`는 빌드가 되는지, launch와 URDF에 오류가 없는지, 충돌 표시나 50MB가 넘는 파일이 있는지 확인합니다. 빨간 X를 누르면 실패한 단계가 나옵니다. 빌드 오류는 `빌드` 단계를 펼쳐서 확인하고, 다른 오류는 PR의 `Files changed`에서 해당 줄 아래를 확인하세요.

Git을 처음 쓰는 PC에서는 커밋하기 전에 저장소 폴더에서 이름과 메일을 설정해야 합니다. 메일은 GitHub의 Settings → Emails에 나오는 `@users.noreply.github.com` 주소를 넣으세요. 본인 메일 주소를 넣으면 커밋에 공개됩니다.

```bash
git config user.name "GitHub 아이디"
git config user.email "noreply 주소"
```

터미널에서 push할 때 비밀번호를 물어보면 GitHub 비밀번호가 아니라 personal access token을 입력해야 합니다. VS Code의 Source Control에서 push하면 로그인 창이 뜹니다.

## 출처와 라이선스

이 저장소의 코드는 Apache-2.0 라이선스이고, 누구나 수정해서 쓸 수 있습니다. 월드는 [Nav2의 warehouse.sdf](https://github.com/ros-navigation/nav2_minimal_turtlebot_simulation/blob/jazzy/nav2_minimal_tb4_sim/worlds/warehouse.sdf)(Apache-2.0)에 공용 모델을 추가해서 만들었습니다.

건물, 선반, 의자, 사람 모델은 저장소에 넣지 않았고, 실행할 때 [Gazebo Fuel](https://app.gazebosim.org/fuel)에서 다운로드합니다. 건물과 큰 선반은 CC BY-NC-ND 4.0이라서 수정한 파일을 올리면 안 됩니다. 작은 선반은 CC BY-NC 4.0, 의자 두 종류와 통화하는 사람은 CC BY 4.0, 나머지는 CC0입니다.

외부 코드나 모델을 사용했다면 본인 폴더의 README에 출처와 라이선스를 적어 주세요.
