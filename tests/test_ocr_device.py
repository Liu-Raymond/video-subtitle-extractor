import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')

from backend.tools.ocr import OcrRecogniser
from backend.tools.subtitle_detect import SubtitleDetect


MODEL = SimpleNamespace(DET_MODEL_PATH='det', REC_MODEL_PATH='rec',
                        DET_MODEL_NAME='det-model', REC_MODEL_NAME='rec-model')


class DeviceTests(unittest.TestCase):
    def test_default_recogniser_uses_initialized_gpu(self):
        hardware = Mock()
        hardware.has_cuda.return_value = True
        with patch('backend.tools.ocr.HardwareAccelerator.instance', return_value=hardware), \
             patch('backend.tools.ocr.PaddleModelConfig', return_value=MODEL), \
             patch('backend.tools.ocr.PaddleOCR') as model:
            recogniser = OcrRecogniser()
            recogniser.init_model()
        self.assertIs(recogniser.hardware_accelerator, hardware)
        self.assertEqual(model.call_args.kwargs['device'], 'gpu:0')

    def test_cpu_disables_incompatible_onednn_path(self):
        hardware = Mock()
        hardware.has_cuda.return_value = False
        with patch('backend.tools.ocr.HardwareAccelerator.instance', return_value=hardware), \
             patch('backend.tools.ocr.PaddleModelConfig', return_value=MODEL), \
             patch('backend.tools.ocr.PaddleOCR') as model:
            OcrRecogniser().init_model()
        self.assertEqual(model.call_args.kwargs['device'], 'cpu')
        self.assertFalse(model.call_args.kwargs['enable_mkldnn'])

    def test_detection_is_lazy_and_uses_gpu(self):
        hardware = Mock()
        hardware.has_cuda.return_value = True
        with patch('backend.tools.subtitle_detect.HardwareAccelerator.instance', return_value=hardware), \
             patch('backend.tools.subtitle_detect.PaddleModelConfig', return_value=MODEL), \
             patch('backend.tools.subtitle_detect.TextDetection') as model:
            detector = SubtitleDetect()
            model.assert_not_called()
            detector._init_model()
        self.assertEqual(model.call_args.kwargs['device'], 'gpu:0')


if __name__ == '__main__':
    unittest.main()
