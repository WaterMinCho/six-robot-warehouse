"""Set the six arm angles once on Gazebo model creation and world reset."""

from .robot_description import initial_pose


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
