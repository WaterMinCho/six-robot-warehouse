"""Bounded single-consumer mailbox for a camera stream."""

from threading import Condition


class LatestFrame:
    def __init__(self):
        self._ready = Condition()
        self._pending = None
        self._closed = False

    def put(self, image):
        with self._ready:
            if not self._closed:
                self._pending = image
                self._ready.notify()

    def take(self):
        with self._ready:
            self._ready.wait_for(lambda: self._closed or self._pending is not None)
            image, self._pending = self._pending, None
            return image

    def close(self):
        with self._ready:
            self._closed = True
            self._pending = None
            self._ready.notify()
