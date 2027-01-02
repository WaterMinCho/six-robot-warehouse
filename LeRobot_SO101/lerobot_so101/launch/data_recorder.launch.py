"""Record one passive episode without starting Gazebo or commanding the robot."""

from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from launch import LaunchDescription
from lerobot_so101.data_recorder.storage import DEFAULT_ROOT


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument('output', default_value=str(DEFAULT_ROOT)),
            DeclareLaunchArgument('seconds', default_value='10'),
            DeclareLaunchArgument('wait_for', default_value='none'),
            Node(
                package='lerobot_so101',
                executable='data_recorder',
                namespace='lerobot_so101',
                arguments=[
                    '--output',
                    LaunchConfiguration('output'),
                    '--seconds',
                    LaunchConfiguration('seconds'),
                    '--wait-for',
                    LaunchConfiguration('wait_for'),
                ],
                parameters=[{'use_sim_time': True}],
                output='screen',
            ),
        ]
    )
