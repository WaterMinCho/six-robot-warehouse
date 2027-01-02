"""Regression cases for partial occlusion and separated pin instances."""

import numpy as np
from lerobot_so101.flows.perception.refine import candidates


def test_diagonal_gap_preserves_measured_extent():
    frame = np.zeros((80, 80, 3), dtype=np.uint8)
    frame[20:29, 35:44] = (255, 100, 15)
    frame[33:44, 20:30] = (255, 100, 15)
    (box,) = candidates(frame, ['pin'])
    assert (box.x, box.y, box.width, box.height) == (20, 20, 24, 24)
    assert box.score == (81 + 110) / (24 * 24)


def test_distant_blobs_stay_separate():
    frame = np.zeros((80, 80, 3), dtype=np.uint8)
    frame[5:14, 5:14] = (255, 100, 15)
    frame[50:59, 50:59] = (255, 100, 15)
    assert len(list(candidates(frame, ['pin']))) == 2
