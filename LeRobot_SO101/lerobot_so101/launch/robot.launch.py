import os
import shlex

import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, LogInfo, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.substitutions import ExecutableInPackage
from launch_ros.parameter_descriptions import ParameterValue

from lerobot_so101.ready_gui import GUI_ENGINES

NAME = 'lerobot_so101'


def start_gui(context):
    flags = shlex.split(LaunchConfiguration('gz_flags', default='').perform(context))
    if '-s' not in flags or '-r' not in flags or '-g' in flags:
        raise RuntimeError('so101_gui:=true 사용 시 gz_flags:="-s -r"를 지정하세요.')
    return [ExecuteProcess(
        cmd=[ExecutableInPackage(package=NAME, executable='so101_ready_gui'),
             '--engine', LaunchConfiguration('so101_engine')],
        output='screen',
        on_exit=[LogInfo(msg='SO-101 GUI 종료. 시뮬레이션을 끝내려면 이 터미널에서 Ctrl+C를 누르세요.')],
    )]


def generate_launch_description():
    xacro_file = os.path.join(get_package_share_directory(NAME), 'urdf', 'robot.urdf.xacro')
    urdf = xacro.process_file(xacro_file).toxml()
    # value_type=str이 없으면 URDF를 YAML로 읽으려다 실패함.
    description = ParameterValue(urdf, value_type=str)

    return LaunchDescription([
        DeclareLaunchArgument('so101_gui', default_value='false', choices=['true', 'false']),
        DeclareLaunchArgument('so101_engine', default_value=GUI_ENGINES[0], choices=GUI_ENGINES),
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
        OpaqueFunction(function=start_gui, condition=IfCondition(LaunchConfiguration('so101_gui'))),
    ])
