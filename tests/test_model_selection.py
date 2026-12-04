import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
from backend.config import config, tr
from backend.tools.ocr_languages import SUPPORTED_OCR_LANGUAGES
from backend.tools.paddle_model_config import PaddleModelConfig


class ModelSelectionTests(unittest.TestCase):
    def setUp(self):
        for item in (config.mode, config.language):
            self.addCleanup(setattr, item, 'value', item.value)
        config.language.value = 'ch'

    def test_every_mode_and_supported_language_uses_only_small(self):
        for mode in ('fast', 'auto', 'accurate'):
            config.mode.value = mode
            for language in SUPPORTED_OCR_LANGUAGES:
                with self.subTest(mode=mode, language=language):
                    config.language.value = language
                    with patch('backend.tools.paddle_model_config.os.path.isfile', return_value=True):
                        model = PaddleModelConfig(None)
                    self.assertEqual(model.DET_MODEL_NAME, 'PP-OCRv6_small_det')
                    self.assertEqual(model.REC_MODEL_NAME, 'PP-OCRv6_small_rec')

    def test_language_selector_excludes_unsupported_languages(self):
        self.assertEqual(set(config.language.validator.options), set(SUPPORTED_OCR_LANGUAGES))
        for language in ('korean', 'ar', 'ru', 'pi'):
            self.assertNotIn(language, config.language.validator.options)
        for language in config.language.validator.options:
            self.assertIn(language, tr['Language'])

    def test_unsupported_direct_request_fails_instead_of_using_another_model(self):
        invalid = SimpleNamespace(language=SimpleNamespace(value='korean'))
        with patch('backend.tools.paddle_model_config.config', invalid), self.assertRaisesRegex(ValueError, 'does not support'):
            PaddleModelConfig(None)

    def test_missing_small_fails_instead_of_downloading_default_models(self):
        with tempfile.TemporaryDirectory() as empty, patch('backend.tools.paddle_model_config.BASE_DIR', empty):
            with self.assertRaisesRegex(FileNotFoundError, 'download_ocr_models'):
                PaddleModelConfig(None)
