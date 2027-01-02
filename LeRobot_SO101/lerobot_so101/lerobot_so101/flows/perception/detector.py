"""Pure 2D detectors. No ROS, Gazebo or ground truth access."""

from typing import Protocol

import numpy as np

from .box import Box


class Detector(Protocol):
    metric: str

    def detect(self, bgr: np.ndarray) -> list[Box]: ...


def make_detector(params, camera=None) -> Detector:
    mode = params['backend']
    if mode == 'grouped':
        from .grouped import GroupedHSV

        return GroupedHSV(params, camera)
    from .refine import RefinedDetector
    from .visual_detector import VisualDetector

    if mode == 'hsv':
        return RefinedDetector(None, params['yolo_classes'])
    if mode not in ('hybrid', 'yoloe'):
        raise ValueError(f'Unsupported backend {mode}')
    model = VisualDetector(params)
    if mode == 'yoloe':
        return model
    return RefinedDetector(model, params['yolo_classes'])
