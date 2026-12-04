"""Read-only, offline preflight for a user-selected shared Python environment."""
import importlib.util
from importlib.metadata import PackageNotFoundError, version
import json
import sys


def main():
    modules = ('PySide6', 'qfluentwidgets', 'qframelesswindow', 'cv2', 'PIL',
               'numpy', 'paddle', 'paddleocr', 'paddlex', 'Levenshtein', 'pysrt',
               'wordsegment', 'skimage', 'lmdb', 'pyclipper', 'shapely',
               'showinfm', 'imageio_ffmpeg', 'requests')
    missing = [name for name in modules if importlib.util.find_spec(name) is None]
    versions = {}
    for package in ('paddlepaddle-gpu', 'paddlepaddle', 'paddleocr', 'paddlex', 'PySide6'):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            pass
    errors = []
    if sys.version_info < (3, 12):
        errors.append('Python 3.12 or newer is required')
    paddle = versions.get('paddlepaddle-gpu') or versions.get('paddlepaddle', '')
    if not paddle.startswith('3.'):
        errors.append('Paddle 3.x is required')
    if not versions.get('paddleocr', '').startswith('3.'):
        errors.append('PaddleOCR 3.x is required')
    for package in ('paddleocr', 'paddlex'):
        parts = versions.get(package, '0.0').split('.')
        if len(parts) < 2 or not all(p.isdigit() for p in parts[:2]) or tuple(map(int, parts[:2])) < (3, 7):
            errors.append(f'{package} 3.7 or newer is required for PP-OCRv6')
    result = {'python': sys.executable, 'versions': versions,
              'missing_modules': missing, 'errors': errors}
    print(json.dumps(result, ensure_ascii=False))
    return 1 if missing or errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
