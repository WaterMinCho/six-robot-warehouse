"""Shared topic and storage contract for MCAP recording and replay."""

import json
import shutil
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_path
from rosidl_runtime_py.utilities import get_message

CAMS = ('wrist', 'left_rear', 'right_rear')
CONFIG = get_package_share_path('lerobot_so101') / 'config/data_recorder'
CFG = yaml.safe_load((CONFIG / 'sync.yaml').read_text())
DEFAULT_ROOT = Path.home() / '.local/share/lerobot_so101/recordings'
NS = '/lerobot_so101/'
ARM = ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll', 'gripper']
TOPICS = {
    'joint_states': 'sensor_msgs/msg/JointState',
    'tf': 'tf2_msgs/msg/TFMessage',
    'tf_static': 'tf2_msgs/msg/TFMessage',
    'odom': 'nav_msgs/msg/Odometry',
    'cmd_vel': 'geometry_msgs/msg/Twist',
    '/clock': 'rosgraph_msgs/msg/Clock',
}
for name in ARM:
    TOPICS[f'arm/{name}/cmd_pos'] = 'std_msgs/msg/Float64'
for c in CAMS:
    TOPICS.update(
        {
            f'camera/{c}/image_raw': 'sensor_msgs/msg/Image',
            f'camera/{c}/camera_info': 'sensor_msgs/msg/CameraInfo',
            f'perception/{c}/detections': 'vision_msgs/msg/Detection2DArray',
            f'perception/{c}/metrics': 'std_msgs/msg/String',
        }
    )
TYPES = {t: get_message(typ) for t, typ in TOPICS.items()}


def stamp(t):
    return t.sec * 10**9 + t.nanosec


def full(t):
    return t if t.startswith('/') else NS + t


def read(p):
    return json.loads(p.read_text())


def save(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False))


def size(root):
    return sum(f.stat().st_size for f in root.rglob('*') if f.is_file() and not f.is_symlink())


def remaining(root):
    return min(CFG['limit_bytes'] - size(root), shutil.disk_usage(root).free) - CFG['reserve_bytes']
