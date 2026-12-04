import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import cv2
import numpy as np
from PySide6.QtCore import QMimeData, QTimer, QUrl, QPoint, QPointF, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication
from ui.component.video_preview_worker import VideoPreviewWorker


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_latest_request_does_not_block_event_loop(self):
        with tempfile.TemporaryDirectory() as temp:
            path = str(Path(temp) / 'test.avi')
            writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*'MJPG'), 10, (64, 48))
            for n in range(30):
                writer.write(np.full((48, 64, 3), n * 7, dtype=np.uint8))
            writer.release()
            worker = VideoPreviewWorker()
            frames = []
            worker.frame_ready.connect(lambda path, n, frame: frames.append((n, frame)))
            beats = []
            timer = QTimer()
            timer.timeout.connect(lambda: beats.append(True))
            timer.start(5)
            worker.start()
            try:
                start = time.monotonic()
                for n in range(1, 31):
                    worker.request(path, n)
                self.assertLess(time.monotonic() - start, 0.1)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline and (not any(n == 30 for n, _ in frames) or not beats):
                    self.app.processEvents()
                    time.sleep(0.005)
                self.assertTrue(any(n == 30 for n, _ in frames))
                self.assertAlmostEqual(float(frames[-1][1].mean()), 29 * 7, delta=5)
                self.assertTrue(beats)
            finally:
                worker.stop()
                timer.stop()

    def test_drop_filters_local_video_and_running_task(self):
        from ui.home_interface import HomeInterface
        with tempfile.TemporaryDirectory() as temp:
            video = Path(temp) / 'movie.MKV'
            video.touch()
            text = Path(temp) / 'notes.txt'
            text.touch()
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(str(video)), QUrl.fromLocalFile(str(text)),
                          QUrl('https://example.com/video.mp4')])
            # Exercise the real validation method without constructing the full settings UI.
            home = type('DropTarget', (), {'running_task': False,
                        'VIDEO_EXTENSIONS': HomeInterface.VIDEO_EXTENSIONS})()
            self.assertEqual(HomeInterface._dropped_videos(home, mime), [str(video)])
            home.running_task = True
            self.assertEqual(HomeInterface._dropped_videos(home, mime), [])

    def test_drop_on_preview_adds_real_video_to_task_list(self):
        from ui.home_interface import HomeInterface
        home = HomeInterface()
        home.resize(1100, 750)
        home.show()
        try:
            self.app.processEvents()
            path = str(Path(__file__).resolve().parents[1] / 'test' / 'test_cn.mp4')
            mime = QMimeData()
            mime.setUrls([QUrl.fromLocalFile(path)])
            enter = QDragEnterEvent(QPoint(5, 5), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
            self.app.sendEvent(home.video_display, enter)
            self.assertTrue(enter.isAccepted())
            drop = QDropEvent(QPointF(5, 5), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
            self.app.sendEvent(home.video_display, drop)
            self.assertTrue(drop.isAccepted())
            self.assertEqual(len(home.task_list_component.tasks), 1)
            self.assertEqual(Path(home.task_list_component.tasks[0].path), Path(path))
        finally:
            home.close()

    def test_selection_crop_setting_updates_and_saves_config(self):
        from unittest.mock import patch
        from qfluentwidgets import qconfig
        from backend.config import config
        from ui.advanced_setting_interface import AdvancedSettingInterface
        old = config.cropToSelection.value
        panel = AdvancedSettingInterface()
        try:
            with patch.object(qconfig, 'save') as save:
                panel.crop_to_selection.setChecked(not old)
                self.assertEqual(config.cropToSelection.value, not old)
                self.assertEqual(panel.crop_to_selection.isChecked(), not old)
                save.assert_called()
                panel.crop_to_selection.setChecked(old)
        finally:
            config.cropToSelection.value = old
            panel.close()

    def test_model_selector_updates_and_saves_config(self):
        from unittest.mock import patch
        from qfluentwidgets import qconfig
        from backend.config import config
        from ui.advanced_setting_interface import AdvancedSettingInterface
        old = config.ocrModel.value
        panel = AdvancedSettingInterface()
        try:
            with patch.object(qconfig, 'save') as save:
                for index, expected in ((1, 'v5'), (0, 'v6')):
                    panel.ocr_model.comboBox.setCurrentIndex(index)
                    self.assertEqual(config.ocrModel.value, expected)
                save.assert_called()
        finally:
            config.ocrModel.value = old
            panel.close()

    def test_runtime_selector_saves_shared_interpreter_for_next_launch(self):
        import sys
        from unittest.mock import patch
        from types import SimpleNamespace
        from ui.advanced_setting_interface import AdvancedSettingInterface
        with tempfile.TemporaryDirectory() as temp:
            panel = AdvancedSettingInterface()
            try:
                with patch.dict(os.environ, {'VSE_DATA_HOME': temp}), \
                     patch('ui.advanced_setting_interface.QFileDialog.getOpenFileName', return_value=(sys.executable, '')), \
                     patch('ui.advanced_setting_interface.subprocess.run', return_value=SimpleNamespace(returncode=0, stdout='{}', stderr='')), \
                     patch('ui.advanced_setting_interface.InfoBar.success') as notice:
                    panel.choose_runtime_environment()
                self.assertEqual((Path(temp) / 'config' / 'runtime-path.txt').read_text(encoding='utf-8'), sys.executable)
                notice.assert_called_once()
            finally:
                panel.close()


if __name__ == '__main__':
    unittest.main()
