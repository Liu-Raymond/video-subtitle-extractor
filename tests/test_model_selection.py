import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
from backend.config import config
from backend.tools.paddle_model_config import PaddleModelConfig


class ModelSelectionTests(unittest.TestCase):
    def setUp(self):
        for item in (config.mode, config.ocrModel, config.language):
            self.addCleanup(setattr, item, 'value', item.value)
        config.language.value = 'ch'

    def test_v6_uses_small_for_fast_and_medium_for_other_modes(self):
        config.ocrModel.value = 'v6'
        for mode, size in (('fast', 'small'), ('auto', 'medium'), ('accurate', 'medium')):
            with self.subTest(mode=mode):
                config.mode.value = mode
                with patch('backend.tools.paddle_model_config.os.path.isfile', return_value=True):
                    model = PaddleModelConfig(None)
                self.assertEqual(model.MODEL_VERSION, 'V6')
                self.assertEqual(model.DET_MODEL_NAME, f'PP-OCRv6_{size}_det')
                self.assertEqual(model.REC_MODEL_NAME, f'PP-OCRv6_{size}_rec')

    def test_v5_remains_selectable(self):
        config.ocrModel.value = 'v5'
        config.mode.value = 'fast'
        model = PaddleModelConfig(None)
        self.assertEqual(model.MODEL_VERSION, 'V5')
        self.assertEqual(model.REC_MODEL_NAME, 'PP-OCRv5_mobile_rec')

    def test_v6_uses_v5_for_unsupported_language(self):
        config.ocrModel.value = 'v6'
        config.language.value = 'korean'
        model = PaddleModelConfig(None)
        self.assertEqual(model.MODEL_VERSION, 'V5')
        self.assertEqual(model.REC_MODEL_NAME, 'korean_PP-OCRv5_mobile_rec')

    def test_missing_v6_fails_instead_of_downloading_default_models(self):
        config.ocrModel.value = 'v6'
        with tempfile.TemporaryDirectory() as empty, patch('backend.tools.paddle_model_config.BASE_DIR', empty):
            with self.assertRaisesRegex(FileNotFoundError, 'download_ocr_models'):
                PaddleModelConfig(None)


if __name__ == '__main__':
    unittest.main()
