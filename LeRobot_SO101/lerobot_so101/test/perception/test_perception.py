from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import yaml
from lerobot_so101.flows.perception.detector import Box, make_detector
from lerobot_so101.flows.perception.perception_node import detection_message
from lerobot_so101.flows.perception.preprocessing import as_bgr, validate_camera
from lerobot_so101.flows.perception.visualization import annotate
from std_msgs.msg import Header


def config():
    path = Path(__file__).parents[2] / 'config/perception/default.yaml'
    return yaml.safe_load(path.read_text())['/lerobot_so101/perception']['ros__parameters'] | {
        'backend': 'hsv'
    }


def test_empty_and_header():
    blank = np.zeros((60, 80, 3), np.uint8)
    boxes = make_detector(config()).detect(blank)
    h = Header(frame_id='wrist_camera_optical_frame')
    h.stamp.nanosec = 999
    msg = detection_message(h, boxes)
    assert msg.header == h and not msg.detections


def test_multiple_noise_and_fill():
    img = np.zeros((150, 200, 3), np.uint8)
    img[1:11, 1:11, 1] = 255
    img[40:60, 10:30, 1] = 255
    img[40:50, 10:20, 1] = 0
    img[100:109, 40:50, 1] = 255
    boxes = make_detector(config()).detect(img)
    assert boxes == [Box('test_cube', 1, 1, 10, 10, 1.0), Box('test_cube', 10, 40, 20, 20, 0.75)]
    h = Header(frame_id='right_rear_camera_optical_frame')
    h.stamp.sec = 33
    msg = detection_message(h, boxes)
    det = msg.detections[1]
    assert det.header == h and msg.header == h
    assert (det.bbox.center.position.x, det.bbox.center.position.y) == (20, 50)
    assert (det.bbox.size_x, det.bbox.size_y) == (20.0, 20.0)
    assert det.results[0].hypothesis.score == 0.75
    assert det.results[0].hypothesis.class_id == 'test_cube'
    original = img.copy()
    debug = annotate(img, boxes, 'wrist', 23.5, 'fill')
    assert np.array_equal(img, original) and not np.array_equal(debug, original)


def test_channels_and_calibration():
    rgb = np.array([[[255, 5, 9]]], dtype=np.uint8)
    assert as_bgr(rgb, 'rgb8').tolist() == [[[9, 5, 255]]]
    assert np.array_equal(as_bgr(rgb, 'bgr8'), rgb)
    with pytest.raises(ValueError):
        as_bgr(rgb, 'rgba8')
    validate_camera(640, 480, 'a', (640, 480, 'a'))
    with pytest.raises(ValueError):
        validate_camera(640, 480, 'a', (640, 480, 'b'))


def test_invalid_input():
    with pytest.raises(ValueError):
        make_detector(config() | {'yolo_classes': ['unknown']})
    with pytest.raises(ValueError):
        make_detector(config() | {'backend': 'bad'})


def test_latest_only_and_independent_streams():
    from lerobot_so101.flows.perception.latest import LatestFrame

    a, b = LatestFrame(), LatestFrame()
    a.put(1)
    b.put(5)
    for i in range(2, 101):
        a.put(i)
    assert a.take() == 100
    assert b.take() == 5
    b.put(6)
    b.close()
    assert b.take() is None


def test_prompt_classes_and_examples():
    from lerobot_so101.flows.perception.visual_detector import load_reference

    path = Path(__file__).parents[2] / 'config/perception/visual/prompts.json'
    image, prompts = load_reference(path, config()['yolo_classes'])
    assert image.shape == (512, 480, 3)
    assert prompts['bboxes'].shape == (12, 4)
    assert prompts['cls'].tolist() == [i for i in range(4) for _ in range(3)]
    with pytest.raises(ValueError):
        load_reference(path, ['no_example'])


def test_unknown_checkpoint_is_refused(tmp_path):
    from lerobot_so101.flows.perception.visual_detector import VisualDetector

    checkpoint = tmp_path / 'unknown.pt'
    checkpoint.write_bytes(b'not a model')
    with pytest.raises(ValueError, match='Expected official'):
        VisualDetector({'yolo_weights': checkpoint})


def test_color_and_yolo_keep_separate_evidence():
    from lerobot_so101.flows.perception.refine import RefinedDetector

    frame = np.zeros((100, 150, 3), dtype=np.uint8)
    frame[40:70, 20:50, 1] = 180
    model = SimpleNamespace(detect=lambda bgr: [Box('test_cube', 21, 40, 30, 30, 0.7)])
    detector = RefinedDetector(model, ['test_cube'])
    (hit,) = detector.detect(frame)
    assert hit.metric == 'conf' and hit.score == 0.7 and 20 < hit.x < 21
    model.detect = lambda bgr: []
    (hit,) = detector.detect(frame)
    assert hit.metric != 'conf' and hit.score == 1
    assert not detector.detect(np.zeros_like(frame))


def test_completion_requires_obstruction_and_peer():
    from lerobot_so101.flows.perception.refine import candidates

    image = np.zeros((110, 160, 3), dtype=np.uint8)
    image[40:48, 60:68, 1] = 180
    assert not list(candidates(image, ['test_cube']))
    image[20:50, 100:130, 1] = 180
    assert len(list(candidates(image, ['test_cube']))) == 1
    image[18:48, 60:90] = (0, 170, 180)
    image[40:48, 60:68] = (0, 180, 0)
    boxes = list(candidates(image, ['test_cube']))
    assert len(boxes) == 2 and boxes[-1].metric == 'fit'
