"""Start the camera consumer independently of the warehouse."""

from pathlib import Path

from ament_index_python.packages import get_package_share_path
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

NAME = 'lerobot_so101'


def generate_launch_description():
    default = get_package_share_path(NAME) / 'config/perception/default.yaml'
    python = Path.home() / '.local/share' / NAME / 'venv/bin/python'
    return LaunchDescription(
        [
            DeclareLaunchArgument('config', default_value=str(default)),
            Node(
                package=NAME,
                executable='perception',
                namespace=NAME,
                prefix=str(python) if python.is_file() else None,
                additional_env={
                    'YOLO_AUTOINSTALL': 'false',
                    'YOLO_OFFLINE': 'true',
                    'OMP_NUM_THREADS': '4',
                    'MKL_NUM_THREADS': '4',
                },
                output='screen',
                parameters=[LaunchConfiguration('config'), {'use_sim_time': True}],
            ),
        ]
    )
