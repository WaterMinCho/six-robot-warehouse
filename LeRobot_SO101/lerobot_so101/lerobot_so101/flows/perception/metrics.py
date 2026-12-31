"""Optional per-camera measurements and recording overlay."""

import json
from time import perf_counter_ns, time_ns

import cv2
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String


def observer_factory(node, backend):
    grouped = backend == 'grouped'
    if not node.declare_parameter('publish_metrics', grouped).value:
        return None
    status = String()
    qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)

    def recording(msg):
        status.data = msg.data

    node.create_subscription(String, 'data_recorder/status', recording, qos)
    detector, version = ('opencv_hsv_grouped', '1.3') if grouped else (backend, '0.0.1')
    return lambda camera: Metrics(node, camera, detector, version, status)


class Metrics:
    def __init__(self, node, camera, detector, version, status):
        self.clock = node.get_clock()
        self.publisher = node.create_publisher(String, f'perception/{camera}/metrics', 20)
        self.identity = dict(camera_id=camera, detector_name=detector, detector_version=version)
        self.status = status
        self.received = self.processed = 0
        self.previous = None

    def receive(self):
        self.received += 1
        return time_ns(), self.clock.now().nanoseconds, self.received

    def begin(self, header, receipt):
        wall, sim, n = receipt
        self.processed += 1
        ts = header.stamp.sec * 10**9 + header.stamp.nanosec
        self.row = dict(
            self.identity, timestamp=ts, frame_id=header.frame_id,
            received_wall_ns=wall, received_sim_ns=sim, received_count=n,
            replaced=n - self.processed, previous_timestamp=self.previous,
        )
        self.previous = ts
        self.start = perf_counter_ns()

    def infer(self, detect, bgr):
        start = perf_counter_ns()
        boxes = detect(bgr)
        self.inference_ms = (perf_counter_ns() - start) * 1e-6
        self.preprocessing_ms = (start - self.start) * 1e-6
        return boxes

    def annotate(self, debug):
        recording_label(debug, self.status.data, self.row['timestamp'])

    def error(self, reason):
        self.publish(status='inference_error', error=reason)

    def complete(self, boxes, metric, fps):
        self.publish(
            status='predictions' if boxes else 'empty_unverified',
            predictions=[prediction(box, metric, self.row) for box in boxes],
            inference_latency_ms=self.inference_ms,
            preprocessing_latency_ms=self.preprocessing_ms,
            end_to_end_ms=(time_ns() - self.row['received_wall_ns']) * 1e-6,
            fps=fps,
        )

    def publish(self, **fields):
        self.publisher.publish(String(data=json.dumps({**self.row, **fields})))


def prediction(box, metric, row):
    score_type = {'conf': 'model_confidence', 'fit': 'fit', 'fill': 'pixel_fill'}[box.metric or metric]
    return {
        'class_id': box.label,
        'class_name': box.label.replace('_', ' '),
        'bounding_box': (box.x, box.y, box.width, box.height),
        'center_pixel': box.center,
        'score': box.score,
        'score_type': score_type,
        'timestamp': row['timestamp'],
        'frame_id': row['frame_id'],
    }


def recording_label(debug, episode, timestamp):
    state = 'REC' if episode else 'IDLE'
    cv2.rectangle(debug, (0, 31), (600, 55), (22, 22, 22), -1)
    cv2.putText(
        debug,
        f'{state} {episode or "-"}  t={timestamp} ns',
        (9, 49),
        0,
        0.5,
        (245, 245, 245),
        1,
        cv2.LINE_AA,
    )
