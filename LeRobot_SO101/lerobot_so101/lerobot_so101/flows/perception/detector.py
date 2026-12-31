"""Pure 2D detectors. No ROS, Gazebo or ground truth access."""

from dataclasses import dataclass
from typing import Protocol

import numpy as np


@dataclass(frozen=True)
class Box:
    label: str
    x: float
    y: float
    width: float
    height: float
    score: float
    metric: str = ''

    @property
    def center(self):
        return self.x + self.width / 2, self.y + self.height / 2


class Detector(Protocol):
    metric: str

    def detect(self, bgr: np.ndarray) -> list[Box]: ...


def make_detector(params) -> Detector:
    from .refine import RefinedDetector
    from .visual_detector import VisualDetector

    mode = params['backend']
    if mode == 'hsv':
        return RefinedDetector(None, params['yolo_classes'])
    if mode not in ('hybrid', 'yoloe'):
        raise ValueError(f'Unsupported backend {mode}')
    model = VisualDetector(params)
    if mode == 'yoloe':
        return model
    return RefinedDetector(model, params['yolo_classes'])
