import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build_cpu_installer import cpu_ignore


class PackagingVariantTests(unittest.TestCase):
    def test_cpu_runtime_excludes_gpu_engines_but_keeps_ocr_pipeline(self):
        names = ['paddle', 'paddlepaddle_gpu-3.3.0.dist-info', 'nvidia',
                 'nvidia_cudnn_cu12-9.9.dist-info', 'paddleocr', 'paddlex', 'numpy', 'PySide6']
        excluded = cpu_ignore('runtime/Lib/site-packages', names)
        self.assertTrue(set(names[:4]).issubset(excluded))
        self.assertTrue(set(names[4:]).isdisjoint(excluded))

    def test_stdlib_copy_cannot_bring_site_packages_in_before_filtering(self):
        self.assertIn('site-packages', cpu_ignore('runtime/Lib', ['site-packages', 'email']))
        self.assertNotIn('email', cpu_ignore('runtime/Lib', ['site-packages', 'email']))
