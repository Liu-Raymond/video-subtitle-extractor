
from backend.tools.paddle_model_config import PaddleModelConfig
from backend.tools.hardware_accelerator import HardwareAccelerator
from backend.tools.ocr_region import crop_to_area
import numpy as np
from backend.config import config

try:
    from paddleocr import TextDetection
except ImportError:
    TextDetection = None


class SubtitleDetect:
    """
    文本框检测类，用于检测视频帧中是否存在文本框
    """

    def __init__(self):
        self.text_detector = None

    def _init_model(self):
        hardware_accelerator = HardwareAccelerator.instance()
        model_config = PaddleModelConfig(hardware_accelerator)
        # 使用 TextDetection 公开 API（PaddleOCR 3.x）
        kwargs = {'model_dir': model_config.DET_MODEL_PATH}
        kwargs['device'] = 'gpu:0' if hardware_accelerator.has_cuda() else 'cpu'
        if not hardware_accelerator.has_cuda():
            kwargs['enable_mkldnn'] = False
        if model_config.DET_MODEL_NAME:
            kwargs['model_name'] = model_config.DET_MODEL_NAME
        self.text_detector = TextDetection(**kwargs)

    def detect_subtitle(self, img, sub_area=None):
        """
        检测图像中的文本框
        :param img: 输入图像
        :return: (dt_boxes, elapse) dt_boxes为numpy数组，elapse为耗时
        """
        img, offset_x, offset_y = crop_to_area(img, sub_area if config.cropToSelection.value else None)
        if self.text_detector is None:
            self._init_model()
        results = list(self.text_detector.predict(img))
        if not results:
            return np.array([]), 0
        res = results[0]
        dt_polys = np.array(res.get('dt_polys', []), copy=True)
        if dt_polys.size:
            dt_polys[..., 0] += offset_x
            dt_polys[..., 1] += offset_y
        return dt_polys, 0
