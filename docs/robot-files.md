# 로봇 모델 추가하기

여섯 대를 한 월드에서 실행하려면 토픽 이름이 서로 겹치지 않아야 합니다. ROS 노드에서 `cmd_vel`처럼 `/` 없이 적은 토픽에는 `all.launch.py`가 로봇 이름을 붙여 줍니다. URDF에 넣는 Gazebo 플러그인에는 `/forklift/cmd_vel`처럼 로봇 이름을 직접 적어야 합니다.

아래 예시는 지게차(`forklift`) 기준입니다. 본인 패키지 이름으로 바꿔서 쓰세요.

## 메시

메시 파일은 본인 패키지의 `meshes/` 폴더에 넣고, 경로를 아래처럼 적으세요. 다른 패키지에 있는 메시는 Gazebo가 찾지 못할 수 있습니다.

```xml
<mesh filename="package://forklift/meshes/body.stl"/>
```

텍스처 이미지는 `forklift_body.png`처럼 파일 이름 앞에 로봇 이름을 붙여 주세요. 폴더가 달라도 파일 이름이 같으면 Gazebo가 먼저 불러온 이미지를 재사용해서, 본인 로봇에 다른 로봇의 텍스처가 입혀집니다.

## 바퀴 플러그인

토픽과 프레임 이름을 적는 아래 다섯 태그는 `DiffDrive`와 `AckermannSteering`에서 똑같이 씁니다. 바퀴 관절, 반지름, 바퀴 간격은 로봇에 맞게 따로 추가해 주세요.

```xml
<topic>/forklift/cmd_vel</topic>
<odom_topic>/forklift/odom</odom_topic>
<tf_topic>/forklift/tf</tf_topic>
<frame_id>odom</frame_id>
<child_frame_id>base_footprint</child_frame_id>
```

`odom` 좌표의 원점은 로봇의 시작 위치입니다. 월드 좌표가 필요하면 `odom`의 x, y를 시작 방향(yaw)만큼 회전시킨 뒤 시작 위치를 더하세요. 시작 위치와 yaw 값은 `all.launch.py`에 있습니다.

URDF의 최상위 링크는 `base_footprint`로 두고, `base_link`를 fixed joint로 연결해 주세요. 지금 들어 있는 파일도 같은 구조입니다. Gazebo는 fixed joint로 연결된 `base_link`를 `base_footprint`에 합치기 때문에, 플러그인에도 `base_footprint`를 적어야 합니다.

## 로봇 이름을 직접 적는 다른 플러그인

| 플러그인 | 설정 |
|---|---|
| 드론 모터(`MulticopterMotorModel`), 드론 속도 제어(`MulticopterVelocityControl`) | `robotNamespace`에 `quaclon` 입력 |
| 물체 부착(`DetachableJoint`) | `attach_topic`, `detach_topic`, `output_topic`을 로봇 이름으로 시작 |
| 카메라, 라이다, IMU | `topic`은 로봇 이름으로 시작, `gz_frame_id`에는 센서가 달린 링크 이름 입력 |

`DetachableJoint`는 시뮬레이션이 시작되자마자 물체를 붙입니다. 실행한 뒤 `detach_topic`에 적은 토픽으로 메시지를 보내서 한 번 떼어 주세요.

## ros2_control

`gz_ros2_control` 플러그인에는 아래 설정을 꼭 넣어 주세요. 빠지면 플러그인이 URDF를 계속 기다리느라 Gazebo 전체가 멈춥니다.

```xml
<ros>
  <namespace>/forklift</namespace>
  <remapping>/tf:=tf</remapping>
</ros>
```

두산의 M0609 파일(`dsr_description2`)은 Gazebo용 설정에서 네임스페이스가 비어 있습니다. `robot.launch.py`에서 xacro 파일을 처리할 때 아래처럼 값을 넘기면 채워집니다.

```python
urdf = xacro.process_file(
    xacro_file, mappings={'namespace': 'm0609', 'use_gazebo': 'true'}).toxml()
```

## 브리지

브리지는 ROS 토픽과 Gazebo 토픽을 연결합니다. 브리지가 없으면 `/forklift/cmd_vel`을 보내도 바퀴가 움직이지 않습니다. 본인 패키지에 `config/bridge.yaml`을 만들고 토픽마다 항목을 하나씩 추가하세요.

```yaml
- ros_topic_name: cmd_vel
  gz_topic_name: /forklift/cmd_vel
  ros_type_name: geometry_msgs/msg/Twist
  gz_type_name: gz.msgs.Twist
  direction: ROS_TO_GZ
```

`ros_topic_name`에는 `/`를 붙이지 마세요. launch가 앞에 로봇 이름을 붙여 줍니다. 그다음 `robot.launch.py`의 `LaunchDescription` 목록 안에 아래 브리지 노드를 추가하세요.

```python
Node(
    package='ros_gz_bridge',
    executable='parameter_bridge',
    parameters=[{'config_file': os.path.join(
        get_package_share_directory(NAME), 'config', 'bridge.yaml')}],
),
```

## RViz

tf 토픽이 로봇마다 따로 있어서, RViz를 실행할 때 어느 로봇의 tf를 볼지 지정해야 로봇이 보입니다.

```bash
rviz2 --ros-args -r /tf:=/forklift/tf -r /tf_static:=/forklift/tf_static
```

## 센서

월드에는 카메라, 라이다, IMU용 플러그인만 들어 있습니다. 접촉, 힘·토크, 고도계 센서를 쓰려면 `common` 폴더의 월드에 플러그인을 추가해야 하니 @WaterMinCho에게 알려 주세요.

## 다른 패키지를 쓸 때

코드나 launch에서 새 ROS 패키지를 쓰면 본인 폴더의 `package.xml`에 적어 주세요. 적어 두면 다른 분이 `rosdep install`을 실행할 때 같이 설치됩니다.

```xml
<exec_depend>nav2_bringup</exec_depend>
```
