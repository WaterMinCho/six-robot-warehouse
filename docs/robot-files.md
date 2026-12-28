# 로봇 파일을 넣을 때

여섯 대를 한 창고에 켜려면 토픽 이름이 겹치지 않아야 합니다. `all.launch.py`는 ROS 노드에만 로봇 이름을 붙입니다. URDF 안에 적는 Gazebo 플러그인에는 로봇 이름을 직접 적어야 합니다.

아래 예시는 지게차(`forklift`)입니다. 자기 패키지 이름으로 바꿔 적어 주세요.

## 메시

메시 파일은 내 패키지의 `meshes/` 폴더에 두고 이렇게 적습니다.

```xml
<mesh filename="package://forklift/meshes/body.stl"/>
```

다른 패키지에 있는 메시는 Gazebo가 찾지 못할 수 있습니다.

색을 입히는 그림 파일은 `forklift_body.png`처럼 로봇 이름을 앞에 붙여 주세요. 폴더가 달라도 파일 이름이 같으면 Gazebo가 먼저 읽은 그림을 돌려 써서, 내 로봇에 다른 로봇의 그림이 나옵니다.

## 바퀴 플러그인

이름을 적는 아래 다섯 태그는 `DiffDrive`와 `AckermannSteering`이 같습니다. 바퀴 관절, 반지름, 바퀴 사이 거리는 따로 더해 주세요.

```xml
<topic>/forklift/cmd_vel</topic>
<odom_topic>/forklift/odom</odom_topic>
<tf_topic>/forklift/tf</tf_topic>
<frame_id>odom</frame_id>
<child_frame_id>base_footprint</child_frame_id>
```

`odom`은 로봇이 켜진 자리를 (0, 0)으로 셉니다. 월드 좌표가 필요하면 `odom`의 x, y를 시작 방향만큼 돌린 다음 시작 자리를 더합니다. 시작 자리와 방향은 `all.launch.py`에 있습니다.

URDF의 맨 위 링크는 `base_footprint`로 두고, `base_link`를 고정 관절로 붙여 주세요. 처음 들어 있는 파일도 그렇게 돼 있습니다. Gazebo 안에서는 고정 관절로 붙은 `base_link`가 `base_footprint`에 합쳐지므로, 플러그인에는 `base_footprint`로 적습니다.

## 이름을 적는 다른 플러그인

| 플러그인 | 적는 것 |
|---|---|
| 드론 모터(`MulticopterMotorModel`), 드론 속도 제어(`MulticopterVelocityControl`) | `robotNamespace`에 `quaclon` |
| 물건 붙이기(`DetachableJoint`) | `attach_topic`, `detach_topic`, `output_topic`을 로봇 이름으로 시작하게 |
| 카메라, 라이다, IMU | `topic`을 로봇 이름으로 시작하게, `gz_frame_id`에 센서가 달린 링크 이름 |

`DetachableJoint`는 켜자마자 물건을 붙입니다. 켠 다음 `detach_topic`으로 한 번 떼어야 합니다.

## ros2_control

`gz_ros2_control` 플러그인 안에는 아래 내용을 꼭 넣습니다. 빠지면 플러그인이 URDF를 계속 기다려서 Gazebo 전체가 멈춥니다.

```xml
<ros>
  <namespace>/forklift</namespace>
  <remapping>/tf:=tf</remapping>
</ros>
```

두산의 M0609 파일(`dsr_description2`)을 Gazebo에서 쓸 때는 이 칸이 비어 있습니다. `robot.launch.py`에서 xacro 파일을 읽을 때 값을 넘기면 채워집니다.

```python
urdf = xacro.process_file(
    xacro_file, mappings={'namespace': 'm0609', 'use_gazebo': 'true'}).toxml()
```

## 브리지

브리지는 ROS 토픽과 Gazebo 토픽을 이어 줍니다. 빠지면 `/forklift/cmd_vel`을 보내도 바퀴가 돌지 않습니다. 내 패키지에 `config/bridge.yaml`을 만들고 토픽마다 한 항목씩 적습니다.

```yaml
- ros_topic_name: cmd_vel
  gz_topic_name: /forklift/cmd_vel
  ros_type_name: geometry_msgs/msg/Twist
  gz_type_name: gz.msgs.Twist
  direction: ROS_TO_GZ
```

ROS 쪽 이름에는 `/`를 붙이지 않습니다. launch가 앞에 로봇 이름을 붙입니다. 그리고 `robot.launch.py`에 브리지를 더합니다.

```python
Node(
    package='ros_gz_bridge',
    executable='parameter_bridge',
    parameters=[{'config_file': os.path.join(
        get_package_share_directory(NAME), 'config', 'bridge.yaml')}],
),
```

## RViz

tf가 로봇마다 따로 있어서, 어느 로봇의 tf를 볼지 적어야 로봇이 보입니다.

```bash
rviz2 --ros-args -r /tf:=/forklift/tf -r /tf_static:=/forklift/tf_static
```

## 센서

월드에는 카메라, 라이다, IMU용 플러그인만 들어 있습니다. 접촉, 힘·토크, 고도계 센서가 필요하면 `common` 폴더의 월드에 플러그인을 더해야 하니 @WaterMinCho에게 알려 주세요.
