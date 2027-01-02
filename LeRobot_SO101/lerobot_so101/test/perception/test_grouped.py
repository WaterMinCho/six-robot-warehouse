from pathlib import Path

import numpy as np
import pytest
import yaml

from lerobot_so101.flows.perception.grouped import GroupedHSV


@pytest.fixture
def params():
    path = Path(__file__).parents[2] / 'config/perception/grouped.yaml'
    return yaml.safe_load(path.read_text())['/lerobot_so101/perception']['ros__parameters']


def test_rgb_classes_and_original_image(params):
    rgb = np.zeros((480, 640, 3), np.uint8)
    model = GroupedHSV(params, 'wrist')
    assert model.detect(rgb[:, :, ::-1].copy()) == []
    rgb[5:30, 100:125, 0] = 255
    rgb[90:120, 200:230, 1] = 255
    rgb[300:329, 305:334, :2] = 255
    rgb[360:385, 100:125, 2] = 255
    bgr = rgb[:, :, ::-1].copy()
    original = bgr.copy()
    boxes = model.detect(bgr)
    assert [b.label for b in boxes] == ['red_cube', 'green_cube', 'yellow_cube']
    assert np.array_equal(original, bgr)
    assert model.metric == 'fill' and boxes[0].score == 1
    assert boxes[0].center == (112.5, 17.5)


def test_camera_specific_occlusion_and_fill(params):
    frame = np.zeros((480, 640, 3), np.uint8)
    frame[20:30, 10:20, 2] = 255
    frame[20:30, 50:60, 2] = 255
    frame[0, 0, 2] = 255
    (box,) = GroupedHSV(params, 'wrist').detect(frame)
    assert (box.x, box.y, box.width, box.height, box.score) == (10, 20, 50, 10, 0.4)
    for camera in ('left_rear', 'right_rear'):
        assert len(GroupedHSV(params, camera).detect(frame)) == 2


def test_invalid_interval(params):
    params['ranges']['red_cube'] = [1, 2, 3]
    with pytest.raises(ValueError, match='red_cube'):
        GroupedHSV(params, 'wrist')
