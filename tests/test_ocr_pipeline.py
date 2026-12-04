import os
import queue
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')

from backend.tools.ocr_progress import OcrProgress
from backend.tools import subtitle_ocr


class ProgressTests(unittest.TestCase):
    def test_sparse_frames_are_not_percentages(self):
        progress = OcrProgress(30000, 25)
        self.assertAlmostEqual(progress.update(3000, 100), 10)
        progress.total = 1000
        self.assertAlmostEqual(progress.update(9000, 200), 20)
        self.assertEqual(progress.update(30000, 1000), 99)

    def test_vsf_time_identifiers_and_monotonicity(self):
        progress = OcrProgress(30000, 25, True)
        self.assertAlmostEqual(progress.update(4800, 100), 10)
        progress.total = 2000
        self.assertEqual(progress.update(5000, 101), 10)


class PipelineTests(unittest.TestCase):
    def run_handler(self, tasks, recogniser, extract=None):
        with tempfile.TemporaryDirectory() as temp:
            raw = str(Path(temp) / 'raw.txt')
            progress = queue.Queue()
            task_queue = queue.Queue()
            for task in tasks:
                task_queue.put(task)
            errors = []

            def run():
                try:
                    subtitle_ocr.subtitle_extract_handler(task_queue, progress, 'video.mp4', raw,
                                                         None, SimpleNamespace(HARDWARD_ACCELERATOR=None, REC_CHAR_TYPE='ch'))
                except Exception as error:
                    errors.append(error)

            with patch.object(subtitle_ocr, 'OcrRecogniser', recogniser), \
                 patch.object(subtitle_ocr.cv2, 'VideoCapture') as capture, \
                 patch.object(subtitle_ocr, 'extract_subtitles', side_effect=extract):
                capture.return_value.isOpened.return_value = True
                capture.return_value.read.return_value = (True, object())
                worker = threading.Thread(target=run, daemon=True)
                worker.start()
                worker.join(5)
                self.assertFalse(worker.is_alive(), 'OCR pipeline deadlocked')
                messages = []
                while not progress.empty():
                    messages.append(progress.get_nowait())
                return errors, messages, Path(raw).read_text() if Path(raw).exists() else None, \
                    Path(raw + '.partial').read_text() if Path(raw + '.partial').exists() else None

    def test_initialization_failure_unblocks_full_producer(self):
        tasks = [(100, n, None, None, None, None) for n in range(1, 100)]

        def fail():
            raise RuntimeError('model initialization failed')

        errors, messages, raw, partial = self.run_handler(tasks, fail)
        self.assertTrue(errors)
        self.assertTrue(any(m[0] == -3 and 'model initialization failed' in m[1] for m in messages))
        self.assertFalse(any(m[0] == -1 for m in messages))
        self.assertIsNone(raw)

    def test_producer_failure_unblocks_waiting_consumer(self):
        errors, messages, _, _ = self.run_handler([('malformed',)], SimpleNamespace)
        self.assertTrue(errors)
        self.assertEqual(messages[-1][0], -3)

    def test_success_writes_before_completion(self):
        def extract(data, recogniser, frame, lines, *args):
            lines.append(f"{data['i']}\ttext\n")

        tasks = [(2, 1, None, None, None, None), (2, -1, None, None, None, None)]
        errors, messages, raw, partial = self.run_handler(tasks, SimpleNamespace, extract)
        self.assertFalse(errors)
        self.assertEqual(raw, '1\ttext\n')
        self.assertIsNone(partial)
        self.assertEqual(messages[-1][0], -1)

    def test_inference_failure_preserves_completed_lines(self):
        def extract(data, recogniser, frame, lines, *args):
            if data['i'] == 2:
                raise RuntimeError('inference failed')
            lines.append('completed\n')

        tasks = [(3, n, None, None, None, None) for n in (1, 2)]
        errors, messages, raw, partial = self.run_handler(tasks, SimpleNamespace, extract)
        self.assertTrue(errors)
        self.assertIsNone(raw)
        self.assertEqual(partial, 'completed\n')
        self.assertEqual(messages[-1][0], -3)


if __name__ == '__main__':
    unittest.main()
