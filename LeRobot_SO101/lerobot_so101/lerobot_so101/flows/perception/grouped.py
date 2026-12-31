"""Group visible fragments of the same cube within a camera-specific pixel extent."""

import cv2
import numpy as np

from .box import Box


def configure(declare, kind, cameras):
    keys = ('kernel', 'group_min_pixels', 'max_area')
    params = {key: declare(key, kind.INTEGER).value for key in keys}
    for group, names in [('ranges', ('red_cube', 'green_cube', 'yellow_cube')), ('extent', cameras)]:
        params[group] = {
            name: declare(f'{group}.{name}', kind.INTEGER_ARRAY).value for name in names
        }
    return params


def merge_fragments(contours, extent):
    max_w, max_h = extent
    parts = [(x, y, x + w, y + h) for x, y, w, h in map(cv2.boundingRect, contours) if w * h >= 2]
    # Prefer the smallest enclosing diagonal, then preserve contour order on ties.
    while len(parts) > 1:
        best = None
        for i, a in enumerate(parts):
            for j, b in enumerate(parts[:i]):
                x, y = min(a[0], b[0]), min(a[1], b[1])
                u, v = max(a[2], b[2]), max(a[3], b[3])
                if u - x <= max_w and v - y <= max_h:
                    candidate = ((u - x) ** 2 + (v - y) ** 2, i, j, (x, y, u, v))
                    if best is None or candidate < best:
                        best = candidate
        if best is None:
            break
        _, i, j, merged = best
        parts[j] = merged
        parts.pop(i)
    return parts


class GroupedHSV:
    metric = 'fill'
    fps_window = 50
    depth = 10

    @staticmethod
    def validate_size(width, height):
        if (width, height) != (640, 480):
            raise ValueError('Grouped HSV expects 640x480')

    def __init__(self, config, camera):
        self.extent = config['extent'][camera]
        self.minimum, self.maximum = config['group_min_pixels'], config['max_area']
        self.kernel = np.ones((config['kernel'],) * 2, np.uint8)
        self.ranges = {}
        for label, values in config['ranges'].items():
            if not values or len(values) % 6:
                raise ValueError(f'Invalid HSV intervals for {label}')
            self.ranges[label] = [
                (tuple(values[i : i + 3]), tuple(values[i + 3 : i + 6]))
                for i in range(0, len(values), 6)
            ]

    def detect(self, bgr):
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        boxes = []
        for label, intervals in self.ranges.items():
            raw = np.zeros(hsv.shape[:2], np.uint8)
            for bounds in intervals:
                raw |= cv2.inRange(hsv, *bounds)
            mask = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, self.kernel)
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for x, y, u, v in merge_fragments(contours, self.extent):
                # Closing joins edges. Only original pixels contribute to the fill.
                area = cv2.countNonZero(raw[y:v, x:u])
                w, h = u - x, v - y
                if self.minimum <= area <= self.maximum and min(w, h) >= 2:
                    boxes.append(Box(label, x, y, w, h, area / (w * h)))
        return boxes
