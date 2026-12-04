"""Run real OCR and SRT generation on a short local sample (no model downloads)."""
import argparse
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')
os.environ.setdefault('PADDLE_PDX_CACHE_HOME', str(ROOT / '.cache' / 'paddlex'))


def main():
    import cv2
    import paddle
    import pysrt
    from backend.config import config
    from backend.bean.subtitle_area import SubtitleArea
    from backend.main import SubtitleExtractor

    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['fast', 'auto', 'accurate'], default='fast')
    parser.add_argument('--cpu', action='store_true')
    parser.add_argument('--model', choices=['v6', 'v5'], default='v6')
    args = parser.parse_args()
    output = ROOT / 'validation-output'
    output.mkdir(exist_ok=True)
    sample = output / f'sample-{args.mode}.mp4'
    cap = cv2.VideoCapture(str(ROOT / 'test' / 'test_cn.mp4'))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(str(sample), cv2.VideoWriter_fourcc(*'mp4v'), fps, (width, height))
    for _ in range(round(fps * 6)):
        ok, frame = cap.read()
        if not ok:
            break
        writer.write(frame)
    writer.release()
    cap.release()
    config.mode.value = args.mode
    config.ocrModel.value = args.model
    config.language.value = 'ch'
    config.hardwareAcceleration.value = not args.cpu
    config.debugNoDeleteCache.value = True
    extractor = SubtitleExtractor(str(sample))
    extractor.sub_area = SubtitleArea(int(height * 0.55), height, 0, width)
    progress = []
    extractor.add_progress_listener(lambda ocr, frames, total, done, post=0:
                                   progress.append({'seconds': round(time.monotonic() - start, 3),
                                                    'ocr': ocr, 'frames': frames, 'post': post}))
    start = time.monotonic()
    extractor.run()
    subtitles = pysrt.open(extractor.subtitle_output_path, encoding='utf-8')
    if not subtitles or not any(item.text.strip() for item in subtitles):
        raise AssertionError('Generated SRT is empty')
    result = {'paddle': paddle.__version__, 'cuda': paddle.version.cuda(),
              'gpu_count': paddle.device.cuda.device_count(), 'mode': args.mode,
              'accelerator': extractor.hardware_accelerator.accelerator_name,
              'model_generation': extractor.model_config.MODEL_VERSION,
              'detection_model': extractor.model_config.DET_MODEL_NAME,
              'recognition_model': extractor.model_config.REC_MODEL_NAME,
              'seconds': round(time.monotonic() - start, 3), 'subtitles': len(subtitles),
              'srt': extractor.subtitle_output_path, 'progress': progress}
    (output / f'result-{args.mode}.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'progress'}, ensure_ascii=False))


if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()
