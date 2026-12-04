import os
from backend.config import BASE_DIR, config
from backend.tools.ocr_languages import SUPPORTED_OCR_LANGUAGES


class PaddleModelConfig:
    """Use the same local PP-OCRv6 small pair in every extraction mode."""

    def __init__(self, hardware_accelerator):
        self.hardware_accelerator = hardware_accelerator
        self.REC_CHAR_TYPE = config.language.value
        if self.REC_CHAR_TYPE not in SUPPORTED_OCR_LANGUAGES:
            raise ValueError(f'PP-OCRv6 small does not support language: {self.REC_CHAR_TYPE}')
        self.MODEL_BASE = os.path.join(BASE_DIR, 'models')
        self.MODEL_VERSION = 'V6'
        self.REC_IMAGE_SHAPE = '3,48,320'
        self.DET_MODEL_NAME = 'PP-OCRv6_small_det'
        self.REC_MODEL_NAME = 'PP-OCRv6_small_rec'
        self.DET_MODEL_PATH = os.path.join(self.MODEL_BASE, 'V6', self.DET_MODEL_NAME + '_infer')
        self.REC_MODEL_PATH = os.path.join(self.MODEL_BASE, 'V6', self.REC_MODEL_NAME + '_infer')
        for directory in (self.DET_MODEL_PATH, self.REC_MODEL_PATH):
            for name in ('inference.json', 'inference.pdiparams', 'inference.yml'):
                if not os.path.isfile(os.path.join(directory, name)):
                    raise FileNotFoundError('PP-OCRv6 small model files are missing. '
                                            'Run scripts/download_ocr_models.py or reinstall the application.')
