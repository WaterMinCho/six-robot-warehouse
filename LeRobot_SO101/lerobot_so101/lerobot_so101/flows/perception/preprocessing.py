"""Input contract shared by the detector backends."""

import cv2
import numpy as np


def as_bgr(image: np.ndarray, encoding: str) -> np.ndarray:
    if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError('Expected an H x W x 3 uint8 image')
    if encoding == 'rgb8':
        return cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    if encoding == 'bgr8':
        return np.ascontiguousarray(image)
    raise ValueError(f'Unsupported encoding {encoding}')


def validate_camera(width, height, frame_id, calibration):
    if not frame_id or (width, height, frame_id) != calibration:
        raise ValueError('Image and CameraInfo dimensions or optical frames differ')
