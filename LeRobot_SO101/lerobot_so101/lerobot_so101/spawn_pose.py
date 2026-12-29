"""Set the six arm angles once on Gazebo model creation and world reset."""

import math
from pathlib import Path
import xml.etree.ElementTree as ET

from ament_index_python.packages import get_package_share_directory
import xacro


def initial_pose():
    path = Path(get_package_share_directory('lerobot_so101')) / 'urdf' / 'robot.urdf.xacro'
    robot = ET.fromstring(xacro.process_file(str(path)).toxml())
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


class SpawnPose:
    def configure(self, entity, sdf, ecm, event_mgr):
        from gz.sim8 import Joint, Model

        model = Model(entity)
        self.targets = [(Joint(model.joint_by_name(ecm, name)), angle)
                        for name, angle in initial_pose().items()]
        self.apply(ecm)

    def apply(self, ecm):
        if not all(joint.valid(ecm) for joint, _ in self.targets):
            raise RuntimeError('SO-101 초기 자세를 적용할 관절이 없습니다.')
        for joint, angle in self.targets:
            joint.reset_position(ecm, [angle])
        print('SO-101 초기 관절 6개 설정 완료', flush=True)

    def reset(self, info, ecm):
        self.apply(ecm)


def get_system():
    return SpawnPose()
