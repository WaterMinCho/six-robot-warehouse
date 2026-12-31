"""Draw BGR debug frames without mutating detector input."""

import cv2


def annotate(bgr, boxes, camera, fps, metric):
    out = bgr.copy()
    font = cv2.FONT_HERSHEY_SIMPLEX
    color = (5, 215, 255)

    def text(label, x, y, size):
        width = cv2.getTextSize(label, font, size, 1)[0][0]
        pt = max(1, min(x, out.shape[1] - width - 3)), y
        for ink, weight in [((12, 18, 25), 4), ((250, 250, 250), 1)]:
            cv2.putText(out, label, pt, font, size, ink, weight, cv2.LINE_AA)

    text(f'{camera}  |  {fps:.1f} FPS  |  {len(boxes)} detections', 10, 24, 0.55)
    for i, box in enumerate(boxes, 1):
        x, y = round(box.x), round(box.y)
        cx, cy = map(round, box.center)
        cv2.rectangle(
            out, (x, y), (round(box.x + box.width) - 1, round(box.y + box.height) - 1), color, 2
        )
        cv2.drawMarker(out, (cx, cy), (230, 40, 255), cv2.MARKER_CROSS, 10, 2)
        text(str(i), x, max(14, y - 4), 0.45)
        label = f'{i}  {box.label}  {box.metric or metric}={box.score:.2f}  ({cx}, {cy})'
        text(label, 10, out.shape[0] - 12 - 20 * (i - 1), 0.48)
    return out
