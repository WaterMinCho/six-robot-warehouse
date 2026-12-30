"""Load the model shared by ROS, Gazebo and the optional GUI."""
import math
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_path
import xacro

NAME = 'lerobot_so101'


def robot_description():
    path = get_package_share_path(NAME) / 'urdf' / 'robot.urdf.xacro'
    return xacro.process_file(str(path)).toxml()


def initial_pose():
    """Read the six controller targets in radians and check their URDF limits."""
    robot = ET.fromstring(robot_description())
    targets = {
        p.findtext('joint_name'): float(p.findtext('initial_position'))
        for p in robot.findall('gazebo/plugin')
        if p.find('joint_name') is not None and p.find('initial_position') is not None
    }
    limits = {j.get('name'): j.find('limit') for j in robot.findall("joint[@type='revolute']")}
    if len(targets) != 6 or targets.keys() != limits.keys() or not all(
        math.isfinite(q) and float(limits[name].get('lower')) <= q <= float(limits[name].get('upper'))
        for name, q in targets.items()
    ):
        raise ValueError('SO-101 Xacro의 초기 관절 각도 6개를 확인하세요.')
    return targets
