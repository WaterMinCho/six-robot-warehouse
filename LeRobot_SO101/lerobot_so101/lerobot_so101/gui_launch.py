"""Shared launch options for running the server before the GUI."""
import shlex

from launch.actions import DeclareLaunchArgument, ExecuteProcess, LogInfo
from launch.substitutions import LaunchConfiguration
from launch_ros.substitutions import ExecutableInPackage

from .ready_gui import GUI_ENGINES
from .robot_description import NAME

SERVER_FLAGS = '-s -r'


def engine_argument():
    return DeclareLaunchArgument('so101_engine', default_value=GUI_ENGINES[0], choices=GUI_ENGINES)


def start_gui(context):
    flags = shlex.split(LaunchConfiguration('gz_flags', default='').perform(context))
    if not all(flag in flags for flag in SERVER_FLAGS.split()) or '-g' in flags:
        raise RuntimeError(f'so101_gui:=true 사용 시 gz_flags:="{SERVER_FLAGS}"를 지정하세요.')
    return [ExecuteProcess(
        cmd=[ExecutableInPackage(package=NAME, executable='so101_ready_gui'),
             '--engine', LaunchConfiguration('so101_engine')],
        output='screen',
        on_exit=[LogInfo(msg='SO-101 GUI 종료. 시뮬레이션을 끝내려면 이 터미널에서 Ctrl+C를 누르세요.')],
    )]
