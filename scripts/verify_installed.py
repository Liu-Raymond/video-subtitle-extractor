"""Offline verification of the complete installed runtime, GUI and GPU OCR."""
import json
import multiprocessing
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    cpu_test = '--cpu' in sys.argv[1:]
    from PySide6.QtWidgets import QApplication
    from backend.config import config, VERSION
    from gui import SubtitleExtractorGUI
    from backend.main import SubtitleExtractor
    from backend.bean.subtitle_area import SubtitleArea
    import cv2
    import paddle
    import pysrt

    if os.environ.get('VSE_BUNDLED_CPU') == '1':
        assert not paddle.is_compiled_with_cuda(), 'CPU edition unexpectedly uses a GPU Paddle runtime'
        cpu_test = True

    data = Path(os.environ['VSE_DATA_HOME'])
    config.checkUpdateOnStartup.value = False
    config.cropToSelection.value = True
    config.hardwareAcceleration.value = not cpu_test
    config.mode.value = 'fast'
    config.language.value = 'ch'
    app = QApplication([])
    window = SubtitleExtractorGUI()
    window.resize(1200, 800)
    window.show()
    app.processEvents()
    sample = ROOT / 'test' / 'test_cn.mp4'
    assert window.homeInterface.load_video(str(sample))
    assert window.advancedSettingInterface.crop_to_selection.isChecked()
    window.homeInterface.video_slider.setValue(60)
    app.processEvents()
    window.close()
    cap = cv2.VideoCapture(str(sample))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    extractor = SubtitleExtractor(str(sample))
    if not cpu_test:
        assert extractor.hardware_accelerator.has_cuda(), 'Packaged Paddle did not activate CUDA'
    extractor.sub_area = SubtitleArea(int(height * .80), int(height * .97), int(width * .05), int(width * .95))
    extractor.subtitle_output_path = str(data / 'verification.srt')
    extractor.run()
    subtitles = pysrt.open(extractor.subtitle_output_path, encoding='utf-8')
    assert len(subtitles) >= 3, 'Packaged extraction produced incomplete subtitles'
    result = {'version': VERSION, 'python': sys.executable, 'paddle': paddle.__version__,
              'paddle_compiled_with_cuda': paddle.is_compiled_with_cuda(),
              'model_generation': extractor.model_config.MODEL_VERSION,
              'detection_model': extractor.model_config.DET_MODEL_NAME,
              'recognition_model': extractor.model_config.REC_MODEL_NAME,
              'cuda': paddle.version.cuda(), 'gui': 'passed', 'crop_to_selection': True,
              'gpu_test_requested': not cpu_test,
              'subtitles': len(subtitles), 'srt': extractor.subtitle_output_path}
    (data / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()
