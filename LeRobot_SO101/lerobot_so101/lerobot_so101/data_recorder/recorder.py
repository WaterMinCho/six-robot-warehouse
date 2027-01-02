"""Passive recorder. Only recording status is published. MCAP contains the original serialized messages."""

import argparse
import json
import math
import os
import signal
import sys
import time
import zlib
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from queue import Full, Queue
from threading import Thread

import rclpy
import rosbag2_py as bag
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.serialization import deserialize_message
from rclpy.signals import SignalHandlerOptions
from rclpy.utilities import remove_ros_args
from std_msgs.msg import String

from .storage import (
    CAMS,
    CFG,
    CONFIG,
    DEFAULT_ROOT,
    TOPICS,
    TYPES,
    full,
    remaining,
    save,
    size,
    stamp,
)


class Recorder(Node):
    def __init__(self, root=DEFAULT_ROOT, wait_for=()):
        super().__init__(
            'data_recorder',
            namespace='lerobot_so101',
            automatically_declare_parameters_from_overrides=True,
        )
        if not self.get_parameter('use_sim_time').value:
            self.set_parameters([rclpy.parameter.Parameter('use_sim_time', value=True)])
        self.root = Path(root).expanduser().resolve()
        self.raw = self.root / 'raw'
        self.raw.mkdir(parents=True, exist_ok=True)
        self.required = [
            f'perception/{camera}/{topic}' for camera in wait_for for topic in ('detections', 'metrics')
        ]
        self.cameras = {}
        self.detector = None
        self.cancelled = False
        self.status = self.create_publisher(
            String,
            'data_recorder/status',
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
        )
        self.active, self.sim, self.static = False, 0, None
        self.tick, self.seen = time.monotonic(), Counter()
        for t, typ in TYPES.items():
            qos = QoSProfile(depth=64, reliability=ReliabilityPolicy.BEST_EFFORT)
            if t.endswith('/image_raw'):
                qos = QoSProfile(depth=20, reliability=ReliabilityPolicy.RELIABLE)
            if t == 'tf_static':
                qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.create_subscription(typ, t, lambda b, t=t: self.receive(t, b), qos, raw=True)

    def receive(self, t, b):
        wall = time.time_ns()
        self.seen[t] += 1
        if t.endswith('/camera_info'):
            info = deserialize_message(b, TYPES[t])
            self.cameras[t.split('/')[1]] = {
                'frame_id': info.header.frame_id,
                'width': info.width,
                'height': info.height,
                'K': list(info.k),
                'D': list(info.d),
                'P': list(info.p),
            }
        if t.endswith('/metrics') and self.detector is None:
            try:
                metrics = json.loads(deserialize_message(b, TYPES[t]).data)
                self.detector = {key: metrics[key] for key in ('detector_name', 'detector_version')}
            except (ValueError, KeyError, TypeError):
                self.get_logger().warning('Invalid detector metadata', throttle_duration_sec=5)
        if t == '/clock':
            s = stamp(deserialize_message(b, TYPES[t]).clock)
            if self.active and s < self.sim:
                self.reason = 'clock_reversed'
                return
            if s != self.sim:
                self.tick = time.monotonic()
            self.sim = s
        event = (t, b, self.sim, wall)
        if t == 'tf_static':
            self.static = event
        if not self.active or self.reason:
            return
        try:
            self.queue.put_nowait(event)
        except Full:
            self.reason = 'writer_backpressure'

    def spin(self, sec):
        end = time.monotonic() + sec
        while time.monotonic() < end:
            rclpy.spin_once(self, timeout_sec=0.02)

    def ready(self):
        start = time.monotonic()
        while True:
            if self.cancelled:
                raise InterruptedError('recording cancelled')
            missing = [c for c in CAMS if not self.seen[f'camera/{c}/image_raw']]
            pending = [t for t in self.required if not self.seen[t]]
            if self.static and self.sim and not missing and not pending:
                return
            if time.monotonic() - start > 15:
                save(
                    self.root / f'missing_{time.time_ns()}.json',
                    {
                        'missing_rgb': missing,
                        'missing_perception': pending,
                        'clock': bool(self.sim),
                        'static_tf': bool(self.static),
                    },
                )
                raise TimeoutError(f'Inputs not ready. Missing RGB: {missing}, perception: {pending}')
            self.spin(0.1)

    def disk(self):
        try:
            with (self.path / 'events.jsonl').open('x') as events:
                for t, b, sim, wall in iter(self.queue.get, None):
                    self.writer.write(full(t), b, max(self.start, sim))
                    self.counts[t] += 1
                    events.write(
                        json.dumps([t, self.counts[t], sim, wall, zlib.crc32(b)], separators=(',', ':'))
                        + '\n'
                    )
        except Exception as e:  # noqa: BLE001 - propagate any writer thread failure to the recording loop.
            self.reason, self.failure = 'writer_failure', repr(e)

    def record(self, seconds):
        if not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('seconds must be positive and finite')
        self.ready()
        if remaining(self.root) < 90_000_000:
            raise RuntimeError('storage reserve')
        idx = max((int(p.name[8:]) for p in self.raw.glob('episode_[0-9]*')), default=0) + 1
        self.path = p = self.raw / f'episode_{idx:06d}'
        p.mkdir()
        self.writer = bag.SequentialWriter()
        self.writer.open(
            bag.StorageOptions(
                uri=str(p / 'rosbag'), storage_id='mcap', storage_config_uri=str(CONFIG / 'mcap.yaml')
            ),
            bag.ConverterOptions('cdr', 'cdr'),
        )
        for i, (t, typ) in enumerate(TOPICS.items(), 1):
            self.writer.create_topic(bag.TopicMetadata(i, full(t), typ, 'cdr'))
        self.reason = self.failure = None
        self.queue, self.counts = Queue(maxsize=192), Counter()
        self.spin(0.07)
        self.start = self.sim
        md = {
            'episode_id': p.name,
            'experiment_id': None,
            'task_id': 'passive',
            'task_instruction': None,
            'random_seed': None,
            'world_name': 'warehouse',
            'robot_model': 'lerobot_so101',
            'camera_configuration': self.cameras,
            'object_configuration': None,
            'simulation_configuration': {
                'time': 'sim_ns',
                'domain': int(os.getenv('ROS_DOMAIN_ID', '0')),
                'partition': os.getenv('GZ_PARTITION'),
            },
            'detector_configuration': None,
            'start_time': self.start,
            'start_wall_ns': time.time_ns(),
            'end_time': None,
            'duration': None,
            'success': None,
            'failure_reason': None,
            'termination_reason': 'open',
            'collection_mode': 'passive',
            'software_version': version('lerobot_so101'),
        }
        save(p / 'metadata.json', md)
        th = Thread(target=self.disk)
        th.start()
        if self.static:
            self.queue.put(self.static)
        self.active = True
        start = check = time.monotonic()
        try:
            self.status.publish(String(data=p.name))
            while not self.cancelled and not self.reason and time.monotonic() - start < seconds:
                rclpy.spin_once(self, timeout_sec=0.012)
                if time.monotonic() - self.tick > CFG['pause_seconds']:
                    self.reason = 'clock_paused'
                if time.monotonic() - check > 0.2:
                    if remaining(self.root) <= 0:
                        self.reason = 'storage_limit'
                    check = time.monotonic()
        finally:
            self.active = False
            self.stop, duration = self.sim, time.monotonic() - start
            while th.is_alive():
                try:
                    self.queue.put(None, timeout=0.1)
                    break
                except Full:
                    pass
            th.join()
            self.writer.close()
            md.update(
                detector_configuration=self.detector,
                end_time=self.stop,
                duration=(self.stop - self.start) / 1e9,
                wall_seconds=duration,
                termination_reason=self.reason
                or ('interrupted' if self.cancelled or sys.exc_info()[0] else 'window_end'),
                failure_reason=self.failure or self.reason,
            )
            save(p / 'metadata.json', md)
            save(p / 'summary.json', {'bytes_before_summary': size(p), 'topics': self.counts})
            self.status.publish(String())
        if self.reason:
            raise RuntimeError(self.reason)
        print(
            p,
            round(duration, 3),
            round(md['duration'], 3),
            size(p),
            [self.counts[f'camera/{c}/image_raw'] for c in CAMS],
            flush=True,
        )
        return p


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds', type=float, default=10)
    parser.add_argument('--output', type=Path, default=DEFAULT_ROOT)
    parser.add_argument(
        '--wait-for', default='none', help='Comma-separated cameras with metrics enabled'
    )
    args = parser.parse_args(remove_ros_args(sys.argv)[1:])
    cameras = [] if args.wait_for == 'none' else args.wait_for.split(',')
    if set(cameras) - set(CAMS):
        parser.error(f'Expected camera names from {CAMS}')
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = Recorder(args.output, cameras)

    def cancel(*_):
        node.cancelled = True

    handlers = {sig: signal.signal(sig, cancel) for sig in (signal.SIGINT, signal.SIGTERM)}
    try:
        node.record(args.seconds)
    except InterruptedError:
        node.get_logger().info('Cancelled before recording')
    finally:
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
        node.destroy_node()
        rclpy.try_shutdown()
