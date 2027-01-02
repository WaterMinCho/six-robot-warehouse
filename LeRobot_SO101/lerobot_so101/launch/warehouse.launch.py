"""Run the team's warehouse server with the SO-101 startup sequence."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

from lerobot_so101.gui_launch import SERVER_FLAGS, engine_argument
from lerobot_so101.robot_description import NAME


def start(context):
    robots = LaunchConfiguration('robots').perform(context)
    if robots != 'all' and robots.split(',').count(NAME) != 1:
        raise RuntimeError('robots 목록에 lerobot_so101을 한 번 포함하세요.')
    shared = PathJoinSubstitution([FindPackageShare('warehouse'), 'launch', 'all.launch.py'])
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(shared),
        launch_arguments={'robots': robots, 'gz_flags': SERVER_FLAGS, 'so101_gui': 'true'}.items(),
    )]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('robots', default_value=NAME,
                              description='lerobot_so101, a list including it, or all'),
        engine_argument(),
        OpaqueFunction(function=start),
    ])
