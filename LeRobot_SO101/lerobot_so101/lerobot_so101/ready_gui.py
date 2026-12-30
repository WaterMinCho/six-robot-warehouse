"""Open a Gazebo client once the mobile SO-101 reaches its configured pose."""
import argparse
import json
import math
import os
import subprocess
import sys
import time

from .spawn_pose import initial_pose

GUI_ENGINES = ('ogre2', 'ogre')


def read_positions():
    try:
        data = subprocess.check_output(
            ['gz', 'topic', '-e', '-t', '/lerobot_so101/joint_states',
             '-n', '1', '--json-output'], timeout=4, text=True)
        # Protobuf may omit the position field when the angle is zero.
        return {joint['name'].split('::')[-1]: float(joint['axis1'].get('position', 0.0))
                for joint in json.loads(data)['joint'] if isinstance(joint.get('axis1'), dict)}
    except (subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def wait_for_pose(targets, read_joints, timeout=75):
    deadline = time.monotonic() + timeout
    hits = 0
    while time.monotonic() < deadline:
        positions = read_joints()
        ready = all(abs(positions.get(name, math.inf) - value) < 0.05
                    for name, value in targets.items())
        hits = hits + 1 if ready else 0
        if hits >= 2:
            return True
        time.sleep(0.45)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', choices=GUI_ENGINES, default=GUI_ENGINES[0])
    args = parser.parse_args()
    try:
        print('SO-101 관절 6개가 초기 자세에 도달할 때까지 기다립니다.', flush=True)
        if not wait_for_pose(initial_pose(), read_positions):
            print('초기 자세 확인 시간 초과. /lerobot_so101/joint_states와 재생 상태를 확인하세요.',
                  file=sys.stderr)
            return 1
        print('SO-101 초기 자세를 두 번 확인했습니다. GUI를 엽니다.', flush=True)
        # Keep the same PID so the ROS launch service owns the GUI lifecycle.
        os.execvp('gz', ['gz', 'sim', '-g', '--render-engine-gui', args.engine])
    except KeyboardInterrupt:
        return 130
