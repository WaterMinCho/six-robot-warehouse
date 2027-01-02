from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from lerobot_so101.gui_launch import engine_argument, start_gui
from lerobot_so101.robot_description import NAME, robot_description


def generate_launch_description():
    bridge_config = get_package_share_path(NAME) / 'config' / 'bridge.yaml'
    # value_type=str이 없으면 URDF를 YAML로 읽으려다 실패함.
    description = ParameterValue(robot_description(), value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument('so101_gui', default_value='false', choices=['true', 'false']),
        engine_argument(),
        # 시작 위치는 all.launch.py에서 넘겨받음.
        *[DeclareLaunchArgument(name, default_value='0.0') for name in ('x', 'y', 'z', 'yaw')],
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': description, 'use_sim_time': True}],
        ),
        Node(
            package='ros_gz_sim',
            executable='create',
            arguments=[
                '-topic', 'robot_description', '-name', NAME,
                '-x', LaunchConfiguration('x'),
                '-y', LaunchConfiguration('y'),
                '-z', LaunchConfiguration('z'),
                '-Y', LaunchConfiguration('yaw'),
            ],
        ),
        Node(
            package='ros_gz_bridge',
            executable='parameter_bridge',
            name='so101_bridge',
            parameters=[{'config_file': str(bridge_config)}],
        ),
        OpaqueFunction(function=start_gui, condition=IfCondition(LaunchConfiguration('so101_gui'))),
    ])
