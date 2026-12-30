"""Run the team's warehouse server with the SO-101 startup sequence."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare

from lerobot_so101.ready_gui import GUI_ENGINES


def start(context):
    robots = LaunchConfiguration('robots').perform(context)
    if robots != 'all' and robots.split(',').count('lerobot_so101') != 1:
        raise RuntimeError('robots 목록에 lerobot_so101을 한 번 포함하세요.')
    shared = PathJoinSubstitution([FindPackageShare('warehouse'), 'launch', 'all.launch.py'])
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(shared),
        launch_arguments={'robots': robots, 'gz_flags': '-s -r', 'so101_gui': 'true'}.items(),
    )]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('robots', default_value='lerobot_so101',
                              description='lerobot_so101, a list including it, or all'),
        DeclareLaunchArgument('so101_engine', default_value=GUI_ENGINES[0], choices=GUI_ENGINES),
        OpaqueFunction(function=start),
    ])
