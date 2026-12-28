import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

NAME = 'lerobot_so101'


def generate_launch_description():
    xacro_file = os.path.join(get_package_share_directory(NAME), 'urdf', 'robot.urdf.xacro')
    # on_stderr가 없으면 xacro 경고 한 줄에 launch 전체가 꺼짐.
    urdf = Command(['xacro ', xacro_file], on_stderr='warn')
    # value_type=str이 없으면 URDF를 YAML로 읽으려다 실패함.
    description = ParameterValue(urdf, value_type=str)

    return LaunchDescription([
        # 시작 자리는 all.launch.py가 넘겨줌.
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
        # 내 노드와 브리지는 여기에 더함.
    ])
