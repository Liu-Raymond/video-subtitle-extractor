"""Decode only the latest requested preview, away from the Qt UI thread."""
import threading

import cv2
from PySide6.QtCore import QThread, Signal


class VideoPreviewWorker(QThread):
    frame_ready = Signal(str, int, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._condition = threading.Condition()
        self._pending = None
        self._stopping = False

    def request(self, path, frame_no):
        with self._condition:
            self._pending = (path, frame_no)
            self._condition.notify()

    def stop(self):
        with self._condition:
            self._stopping = True
            self._condition.notify()
        self.wait()

    def run(self):
        cap = None
        current_path = None
        try:
            while True:
                with self._condition:
                    self._condition.wait_for(lambda: self._stopping or self._pending is not None)
                    if self._stopping:
                        return
                    path, frame_no = self._pending
                    self._pending = None
                if path != current_path:
                    if cap is not None:
                        cap.release()
                    cap = cv2.VideoCapture(path)
                    current_path = path
                if not cap.isOpened():
                    continue
                cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, frame_no - 1))
                ok, frame = cap.read()
                with self._condition:
                    stale = self._stopping or self._pending is not None
                if ok and not stale:
                    self.frame_ready.emit(path, frame_no, frame)
        finally:
            if cap is not None:
                cap.release()
