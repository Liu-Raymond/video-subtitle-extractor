"""Progress for a sparse OCR stream (frame numbers are not percentages)."""


class OcrProgress:
    def __init__(self, frame_count, fps, use_vsf=False):
        self.frame_count = frame_count or 0
        self.fps = fps or 0
        self.use_vsf = use_vsf
        self.total = None
        self.percent = 0.0

    def update(self, frame_no, processed):
        if self.total is not None:
            percent = processed / self.total * 100 if self.total else 0
        elif self.frame_count > 0:
            # VSF's existing task identifier is int(milliseconds / fps).
            position = frame_no * self.fps * self.fps / 1000 if self.use_vsf else frame_no
            percent = position / self.frame_count * 100
        else:
            percent = 0
        self.percent = max(self.percent, min(99.0, max(0.0, percent)))
        return self.percent
