"""ROS receiver with a bounded worker per camera."""

import signal
from collections import deque
from pathlib import Path
from threading import Event, Thread
from time import monotonic

import cv2
import rclpy
from ament_index_python.packages import get_package_share_path
from cv_bridge import CvBridge, CvBridgeError
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import QoSProfile, ReliabilityPolicy
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import CameraInfo, Image
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

from .detector import Detector, make_detector
from .latest import LatestFrame
from .preprocessing import as_bgr, validate_camera
from .visualization import annotate


def detection_message(header, boxes):
    msg = Detection2DArray(header=header)
    for box in boxes:
        item = Detection2D(header=header)
        item.bbox.center.position.x, item.bbox.center.position.y = box.center
        item.bbox.size_x = float(box.width)
        item.bbox.size_y = float(box.height)
        result = ObjectHypothesisWithPose()
        result.hypothesis.class_id = box.label
        result.hypothesis.score = float(box.score)
        item.results.append(result)
        msg.detections.append(item)
    return msg


class CameraStream:
    def __init__(self, node, name, detector: Detector):
        self.name = name
        self.detector = detector
        self.log = node.get_logger().get_child(name)
        self.bridge = CvBridge()
        self.times = deque(maxlen=30)
        self.calibration = None
        self.mailbox = LatestFrame()
        self.worker = Thread(target=self.consume, name=name)
        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.detections = node.create_publisher(
            Detection2DArray, f'perception/{name}/detections', 1
        )
        self.debug = node.create_publisher(Image, f'perception/{name}/debug_image', 1)
        for typ, suffix, callback in [
            (CameraInfo, 'camera_info', self.info),
            (Image, 'image_raw', self.mailbox.put),
        ]:
            node.create_subscription(typ, f'camera/{name}/{suffix}', callback, qos)

    def consume(self):
        while (image := self.mailbox.take()) is not None:
            if not rclpy.ok():
                return
            try:
                self.process(image)
            except (CvBridgeError, cv2.error, ValueError, RuntimeError) as error:
                # Keep failures local to this frame, never publish a false negative.
                if rclpy.ok():
                    self.log.error(f'{type(error).__name__}: {error}', throttle_duration_sec=2)

    def info(self, msg):
        self.calibration = (msg.width, msg.height, msg.header.frame_id)

    def process(self, msg):
        if self.calibration is None:
            self.log.warning('Waiting for CameraInfo', throttle_duration_sec=5)
            return
        validate_camera(msg.width, msg.height, msg.header.frame_id, self.calibration)
        bgr = as_bgr(self.bridge.imgmsg_to_cv2(msg, 'passthrough'), msg.encoding)
        boxes = self.detector.detect(bgr)
        self.times.append(monotonic())
        elapsed = self.times[-1] - self.times[0]
        fps = (len(self.times) - 1) / elapsed if elapsed else 0.0
        debug = annotate(bgr, boxes, self.name, fps, self.detector.metric)
        image = self.bridge.cv2_to_imgmsg(debug, encoding='bgr8')
        image.header = msg.header
        self.detections.publish(detection_message(msg.header, boxes))
        self.debug.publish(image)


class Perception(Node):
    def __init__(self):
        super().__init__('perception')
        kind = Parameter.Type
        schema = {
            'cameras': kind.STRING_ARRAY,
            'backend': kind.STRING,
            'yolo_classes': kind.STRING_ARRAY,
        }
        params = {k: self.declare_parameter(k, v).value for k, v in schema.items()}
        cameras = params['cameras']
        if (
            not cameras
            or len(cameras) != len(set(cameras))
            or set(cameras) - {'wrist', 'left_rear', 'right_rear'}
        ):
            raise ValueError(f'Invalid cameras {cameras}')
        if params['backend'] in ('yoloe', 'hybrid'):
            params['image_size'] = self.declare_parameter('image_size', kind.INTEGER).value
            params['device'] = self.declare_parameter('device', kind.STRING).value
            params['yolo_confidence'] = self.declare_parameter('yolo_confidence', kind.DOUBLE).value
            weights = self.declare_parameter('yolo_weights', kind.STRING).value
            params['yolo_weights'] = Path.home() / '.local/share/lerobot_so101/models' / weights
            params['prompts'] = (
                get_package_share_path('lerobot_so101') / 'config/perception/visual/prompts.json'
            )
        detector = make_detector(params)
        self.streams = [CameraStream(self, name, detector) for name in cameras]
        self.get_logger().info(f'{params["backend"]} / {detector.metric} / {cameras}')


def main(args=None):
    # Parallelism belongs to camera workers, avoid multiplying OpenCV workers.
    cv2.setNumThreads(1)
    # Stop between callbacks so in-flight publications finish before shutdown.
    stop = Event()
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    handlers = {
        sig: signal.signal(sig, lambda *_: stop.set()) for sig in (signal.SIGINT, signal.SIGTERM)
    }
    try:
        node = Perception()
        for stream in node.streams:
            stream.worker.start()
        try:
            while rclpy.ok() and not stop.is_set():
                rclpy.spin_once(node, timeout_sec=0.1)
        finally:
            for stream in node.streams:
                stream.mailbox.close()
            for stream in node.streams:
                stream.worker.join()
            node.destroy_node()
    finally:
        rclpy.try_shutdown()
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
