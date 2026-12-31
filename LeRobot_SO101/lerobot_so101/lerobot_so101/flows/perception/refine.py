"""Optional visual refinement for the color-coded Gazebo fixtures."""

import cv2
import numpy as np

from .detector import Box


def overlap(a, b):
    w = max(0.0, min(a.x + a.width, b.x + b.width) - max(a.x, b.x))
    h = max(0.0, min(a.y + a.height, b.y + b.height) - max(a.y, b.y))
    return w * h / (a.width * a.height + b.width * b.height - w * h)


def components(mask, label):
    # A narrow arm edge can separate the pin head and shaft diagonally.
    # Group nearby pixels, but measure the box and fill on real pixels only.
    group = mask
    if label == 'pin':
        group = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(group)
    for index, row in enumerate(stats[1:], 1):
        x, y, w, h, area = map(int, row)
        if group is not mask:
            region = mask[y : y + h, x : x + w]
            dx, dy, w, h = cv2.boundingRect(region)
            x, y = x + dx, y + dy
            area = cv2.countNonZero(region)
        if min(w, h) < 5 or area < 42 or area / (w * h) < 0.17:
            continue
        yield (
            Box(label, x, y, w, h, area / (w * h)),
            (labels[y : y + h, x : x + w] == index).astype('uint8'),
        )


def complete(fragment, shape, mask, foreground):
    """Slide an intact silhouette from the current frame behind the arm.

    A valid fit must explain the fragment and have almost all missing area
    covered by the robot. No camera coordinates or world positions are used.
    """
    h, w = shape.shape
    rows, cols = mask.shape
    x0 = max(0, fragment.x + fragment.width - w)
    y0 = max(0, fragment.y + fragment.height - h)
    x1 = min(cols, fragment.x + w)
    y1 = min(rows, fragment.y + h)
    if x1 - x0 < w or y1 - y0 < h:
        return None
    visible = np.zeros((y1 - y0, x1 - x0), np.uint8)
    u, v = fragment.x - x0, fragment.y - y0
    region = np.s_[v : v + fragment.height, u : u + fragment.width]
    visible[region] = (
        mask[fragment.y : fragment.y + fragment.height, fragment.x : fragment.x + fragment.width]
        > 0
    )
    hidden = foreground[y0:y1, x0:x1]
    hits = cv2.matchTemplate(visible, shape, cv2.TM_CCORR)
    covered = cv2.matchTemplate(hidden, shape, cv2.TM_CCORR)
    missed = np.maximum(0, shape.sum() - covered - hits)
    # Prefer alignment with real observed edges, penalize exposed background.
    quality = (hits - 0.45 * missed) / max(1, visible.sum())
    _, score, _, (dx, dy) = cv2.minMaxLoc(quality)
    if score < 0.50 or covered[dy, dx] < 0.40 * shape.sum():
        return None
    return Box(fragment.label, x0 + dx, y0 + dy, w, h, min(1.0, score), 'fit')


HSV_RANGES = {
    'test_cube': ((43, 110, 50), (83, 255, 255)),
    'gear': ((0, 195, 75), (7, 255, 255)),
    'pin': ((90, 115, 80), (118, 255, 255)),
    'connector': ((15, 5, 135), (39, 20, 255)),
}


def candidates(bgr, names):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    for label in names:
        mask = cv2.inRange(hsv, *HSV_RANGES[label])
        if label == 'connector':
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        blobs = list(components(mask, label))
        if label != 'test_cube':
            for box, _ in blobs:
                if label == 'connector' and (
                    box.score < 0.48 or box.width * box.height * box.score < 130
                ):
                    continue
                if label == 'pin' and box.width * box.height * box.score < 65:
                    continue
                yield box
            continue
        # A small isolated patch must be supported by a larger same-frame peer
        # and foreground evidence. Failed fits are not promoted to detections.
        intact = [
            (b, m) for b, m in blobs if b.score >= 0.45 and b.width * b.height * b.score >= 100
        ]
        for b, _ in intact:
            yield b
        if not intact:
            continue
        foreground = (
            (cv2.inRange(hsv, (17, 120, 60), (38, 255, 255)) > 0)
            | ((hsv[:, :, 2] < 97) & (hsv[:, :, 0] > 85) & (hsv[:, :, 0] < 135))
        ).astype('uint8')
        for b, _ in blobs:
            if b.width * b.height * b.score >= 100:
                continue
            fits = [complete(b, shape, mask, foreground) for _, shape in intact]
            best = max((f for f in fits if f), key=lambda f: f.score, default=None)
            if best:
                yield best


class RefinedDetector:
    """Color-coded test pieces only. Model and color evidence stay distinguishable."""

    metric = 'fill'

    def __init__(self, model, names):
        if not names or len(set(names)) != len(names) or set(names) - HSV_RANGES.keys():
            raise ValueError(f'Invalid color classes: {names}')
        self.model = model
        self.names = names

    def detect(self, bgr):
        if self.model is None:
            return list(candidates(bgr, self.names))
        neural = self.model.detect(bgr)
        result = []
        for region in candidates(bgr, self.names):
            matching = [
                (overlap(region, item), item) for item in neural if item.label == region.label
            ]
            iou, best = max(matching, key=lambda pair: pair[0], default=(0.0, None))
            if iou >= 0.5:
                # Trust a confident model box more when the visible mask agrees.
                weight = best.score * iou
                coords = [
                    (1 - weight) * a + weight * b
                    for a, b in zip(
                        (region.x, region.y, region.width, region.height),
                        (best.x, best.y, best.width, best.height),
                    )
                ]
                result.append(Box(best.label, *coords, best.score, 'conf'))
            else:
                result.append(region)
        return result
