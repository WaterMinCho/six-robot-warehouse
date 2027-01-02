"""Frozen YOLOE inference with labeled reference patches, never target-frame hints."""

import json
from hashlib import sha256
from pathlib import Path
from threading import Lock

import cv2
import numpy as np

from .detector import Box

SHA256 = '8e439445c87338b79d9ce21dec109f4621e26df67e94d26ea1a98c1e64dce3e3'


def load_reference(path, names):
    spec = json.loads(path.read_text())
    image = cv2.imread(str(path.parent / spec['image']))
    if image is None or not names or len(set(names)) != len(names):
        raise ValueError('Invalid reference image or class list')
    h, w = image.shape[:2]
    boxes, labels = [], []
    for index, name in enumerate(names):
        examples = spec['boxes'].get(name)
        if not examples:
            raise ValueError(f'No visual examples for {name}')
        for x1, y1, x2, y2 in examples:
            if not (0 <= x1 < x2 <= w and 0 <= y1 < y2 <= h):
                raise ValueError('Invalid prompt coordinates')
            boxes.append((x1, y1, x2, y2))
            labels.append(index)
    return image, {'bboxes': np.asarray(boxes, dtype=np.float32), 'cls': np.asarray(labels)}


class VisualDetector:
    metric = 'conf'

    def __init__(self, params):
        weights = Path(params['yolo_weights'])
        if not weights.is_file() or sha256(weights.read_bytes()).hexdigest() != SHA256:
            raise ValueError(f'Expected official yoloe-11s-seg.pt at {weights}')
        self.names = tuple(params['yolo_classes'])
        image, prompts = load_reference(Path(params['prompts']), self.names)
        self.options = {
            'device': params['device'],
            'imgsz': params['image_size'],
            'conf': params['yolo_confidence'],
            'iou': 0.5,
            'max_det': 10,
            'verbose': False,
            'agnostic_nms': True,
        }
        if not 0 < self.options['conf'] <= 1:
            raise ValueError('Invalid confidence threshold')
        from ultralytics import YOLOE

        self.model = YOLOE(str(weights))
        self.lock = Lock()
        # Extract visual embeddings once. The warmup output is never published.
        self.model.predict(source=image, refer_image=image, visual_prompts=prompts, **self.options)
        if len(self.model.names) != len(self.names):
            raise RuntimeError('Visual prompt class count mismatch')
        print(f'YOLOE device={self.model.device} labels={self.names}', flush=True)

    def detect(self, bgr):
        with self.lock:
            result = self.model.predict(source=bgr, **self.options)[0]
            rows = result.boxes.data.cpu().tolist()
        return [
            Box(self.names[int(i)], x, y, x2 - x, y2 - y, score) for x, y, x2, y2, score, i in rows
        ]
