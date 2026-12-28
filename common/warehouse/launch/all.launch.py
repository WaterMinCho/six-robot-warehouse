import os

from ament_index_python.packages import get_package_prefix, get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    AppendEnvironmentVariable,
    DeclareLaunchArgument,
    GroupAction,
    IncludeLaunchDescription,
    LogInfo,
    OpaqueFunction,
    SetEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, PushRosNamespace, SetParameter, SetRemap

# 시작 자리. x, y는 월드 좌표(m), yaw는 바라보는 방향(rad). 0이면 +x쪽을 봄.
ROBOTS = {
    'quaclon': {'x': '-12.5', 'y': '-1.1', 'yaw': '0'},
    'towbot': {'x': '10.1', 'y': '0.5', 'yaw': '1.5708'},
    'forklift': {'x': '10.5', 'y': '-10.0', 'yaw': '0'},
    'lerobot_so101': {'x': '3.8', 'y': '2.6', 'yaw': '0'},
    'm0609': {'x': '1.55', 'y': '5.2', 'yaw': '0'},
    'wall_e': {'x': '-1.6', 'y': '5.2', 'yaw': '0'},
}


def include(package, file_name, **arguments):
    path = os.path.join(get_package_share_directory(package), 'launch', file_name)
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(path), launch_arguments=arguments.items()
    )


def start(context):
    chosen = LaunchConfiguration('robots').perform(context)
    names = {'all': list(ROBOTS), 'none': []}.get(chosen, chosen.split(','))
    wrong = [name for name in names if name not in ROBOTS]
    if wrong:
        raise RuntimeError(f'없는 로봇 이름: {wrong}. 쓸 수 있는 이름: {list(ROBOTS)}')

    # 한 대의 파일이 깨졌거나 패키지가 없으면 그 로봇만 빼고 켬.
    robots, actions = {}, []
    for name in names:
        try:
            robot = include(name, 'robot.launch.py', z='0.02', **ROBOTS[name])
            robot.launch_description_source.get_launch_description(context)
            robots[name] = robot
        except Exception as error:
            message = f'{name}의 launch나 URDF를 읽지 못했습니다: {str(error)[:200]}'
            if len(names) == 1:
                raise RuntimeError(message) from error
            actions.append(LogInfo(msg=f'{message}\n{name} 로봇은 빼고 켭니다.'))

    share = get_package_share_directory('warehouse')
    world = os.path.join(share, 'worlds', 'warehouse.sdf')
    flags = LaunchConfiguration('gz_flags').perform(context)

    # Gazebo가 공용 상자와 로봇 메시를 찾을 폴더. Gazebo를 켜기 전에 정해야 함.
    folders = [os.path.join(share, 'models')]
    folders += [os.path.join(get_package_prefix(name), 'share') for name in robots]
    actions += [AppendEnvironmentVariable('GZ_SIM_RESOURCE_PATH', folder) for folder in folders]

    # 몇 대만 켤 때는 같은 와이파이의 다른 PC와 토픽이 섞이지 않게 함.
    # LOCALHOST에서는 ROS 프로세스가 32개를 넘으면 서로 못 찾는 것이 생겨서, 여섯 대를 다 켤 때는 넣지 않음.
    if len(names) < len(ROBOTS):
        actions.append(SetEnvironmentVariable('ROS_AUTOMATIC_DISCOVERY_RANGE', 'LOCALHOST'))

    actions += [
        include('ros_gz_sim', 'gz_sim.launch.py',
                gz_args=f'{flags} {world}', on_exit_shutdown='true'),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        ),
    ]
    for name, robot in robots.items():
        # 노드와 토픽 앞에 로봇 이름이 붙게 함. tf도 로봇마다 따로 둠(/towbot/tf).
        actions.append(GroupAction([
            PushRosNamespace(name),
            SetParameter('use_sim_time', True),
            SetRemap('/tf', 'tf'),
            SetRemap('/tf_static', 'tf_static'),
            robot,
        ]))
    return actions


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'robots', default_value='all',
            description='all, none, 또는 쉼표로 이은 이름. 예: towbot,forklift'
        ),
        DeclareLaunchArgument(
            'gz_flags', default_value='-r', description='월드 경로 앞에 붙일 Gazebo 옵션'
        ),
        OpaqueFunction(function=start),
    ])
