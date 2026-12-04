import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')

from backend.main import SubtitleExtractor
from backend.bean.subtitle_area import SubtitleArea


class VideoSubFinderTests(unittest.TestCase):
    def run_vsf(self, code, produce_output):
        with tempfile.TemporaryDirectory(prefix='video with spaces ') as temp:
            extractor = SubtitleExtractor.__new__(SubtitleExtractor)
            extractor.video_cap = None
            extractor.frame_count = 90
            extractor.fps = 30
            extractor.frame_height = 1080
            extractor.frame_width = 1920
            extractor.sub_area = SubtitleArea(700, 1080, 0, 1920)
            extractor.temp_output_dir = temp
            extractor.video_path = str(Path(temp) / 'input video.mp4')
            extractor.vsf_subtitle = str(Path(temp) / 'timings.srt')
            extractor.isFinished = False
            extractor._ocr_error = None
            extractor.hardware_accelerator = SimpleNamespace(has_cuda=lambda: True, onnx_providers=[])
            extractor.manage_process = Mock()
            extractor.update_progress = Mock()

            def start(cmd, **kwargs):
                self.assertIsInstance(cmd, list)
                self.assertIn(extractor.video_path, cmd)
                self.assertNotIn('--use_cuda', cmd)
                self.assertFalse(kwargs['shell'])
                if produce_output:
                    Path(extractor.vsf_subtitle).write_text('1\n00:00:00,000 --> 00:00:01,000\ntext\n')
                return SimpleNamespace(returncode=code, poll=lambda: code, pid=123)

            with patch('backend.main.subprocess.Popen', side_effect=start), \
                 patch('backend.main.ProcessManager.instance'):
                extractor.extract_frame_by_vsf()
            self.assertFalse(extractor.vsf_running)

    def test_legacy_exit_code_with_fresh_output(self):
        self.run_vsf(0xFFFFFFFF, True)

    def test_legacy_exit_code_without_output_fails(self):
        with self.assertRaisesRegex(RuntimeError, 'VideoSubFinder exited'):
            self.run_vsf(0xFFFFFFFF, False)

    def test_unexpected_exit_code_fails_even_with_output(self):
        with self.assertRaisesRegex(RuntimeError, 'VideoSubFinder exited'):
            self.run_vsf(2, True)


if __name__ == '__main__':
    unittest.main()
