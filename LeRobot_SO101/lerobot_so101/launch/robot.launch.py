import os

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

NAME = 'lerobot_so101'


def generate_launch_description():
    xacro_file = os.path.join(get_package_share_directory(NAME), 'urdf', 'robot.urdf.xacro')
    urdf = xacro.process_file(xacro_file).toxml()
    # value_type=str이 없으면 URDF를 YAML로 읽으려다 실패함.
    description = ParameterValue(urdf, value_type=str)

    return LaunchDescription([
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
            parameters=[{'config_file': os.path.join(
                get_package_share_directory(NAME), 'config', 'bridge.yaml')}],
        ),
    ])
