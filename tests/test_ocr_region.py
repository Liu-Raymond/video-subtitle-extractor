import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK', 'True')

import numpy as np
from backend.bean.subtitle_area import SubtitleArea
from backend.config import config
from backend.tools.ocr import OcrRecogniser
from backend.tools.ocr_region import crop_to_area
from backend.tools.subtitle_detect import SubtitleDetect
from backend.tools.subtitle_ocr import extract_subtitles


class RegionTests(unittest.TestCase):
    def setUp(self):
        self.image = np.arange(100 * 200 * 3, dtype=np.uint8).reshape(100, 200, 3)
        self.area = SubtitleArea(40, 80, 30, 130)
        old = config.cropToSelection.value
        self.addCleanup(setattr, config.cropToSelection, 'value', old)
        config.cropToSelection.value = True
        self.polys = np.array([[[2, 10], [52, 10], [52, 30], [2, 30]]])

    def test_crop_contains_exact_selection_and_is_contiguous(self):
        image, x, y = crop_to_area(self.image, self.area)
        self.assertEqual((x, y), (30, 40))
        np.testing.assert_array_equal(image, self.image[40:80, 30:130])
        self.assertTrue(image.flags.c_contiguous)

    def test_crop_clips_and_normalizes_bounds(self):
        image, x, y = crop_to_area(self.image, SubtitleArea(110, -10, 220, 10))
        self.assertEqual((x, y), (10, 0))
        self.assertEqual(image.shape, (100, 190, 3))

    def test_invalid_selection_does_not_fall_back_to_full_frame(self):
        for area in (SubtitleArea(5, 5, 10, 20), SubtitleArea(101, 120, 0, 10)):
            with self.assertRaises(ValueError):
                crop_to_area(self.image, area)

    def recogniser(self):
        recogniser = OcrRecogniser.__new__(OcrRecogniser)
        recogniser.recogniser = Mock()
        recogniser.recogniser.predict_iter.return_value = iter([
            {'dt_polys': self.polys, 'rec_texts': ['subtitle'], 'rec_scores': [0.99]}])
        return recogniser

    def test_ocr_receives_crop_and_returns_video_coordinates(self):
        recogniser = self.recogniser()
        boxes, text = recogniser.predict(self.image, self.area)
        received = recogniser.recogniser.predict_iter.call_args.args[0]
        self.assertEqual(received.shape, (40, 100, 3))
        self.assertEqual(boxes, [[(32, 50), (82, 50), (82, 70), (32, 70)]])
        self.assertEqual(text, [('subtitle', 0.99)])

    def test_switch_off_restores_full_frame_input(self):
        config.cropToSelection.value = False
        recogniser = self.recogniser()
        boxes, _ = recogniser.predict(self.image, self.area)
        self.assertIs(recogniser.recogniser.predict_iter.call_args.args[0], self.image)
        self.assertEqual(boxes[0][0], (2, 10))

    def test_detection_receives_crop_and_restores_offsets_without_mutation(self):
        detector = SubtitleDetect()
        detector.text_detector = Mock()
        detector.text_detector.predict.return_value = [{'dt_polys': self.polys}]
        boxes, _ = detector.detect_subtitle(self.image, self.area)
        self.assertEqual(detector.text_detector.predict.call_args.args[0].shape, (40, 100, 3))
        np.testing.assert_array_equal(boxes[0][0], [32, 50])
        np.testing.assert_array_equal(self.polys[0][0], [2, 10])

    def test_cached_result_is_not_offset_a_second_time(self):
        recogniser = Mock()
        lines = []
        boxes = [[(32, 50), (82, 50), (82, 70), (32, 70)]]
        options = SimpleNamespace(REC_CHAR_TYPE='ch', DROP_SCORE=0.75,
                                  SUB_AREA_DEVIATION_RATE=0, DEBUG_OCR_LOSS=False)
        with patch('backend.tools.subtitle_ocr.tqdm.write'):
            extract_subtitles({'i': 1}, recogniser, self.image, lines, self.area,
                              options, boxes, [('subtitle', 0.99)], '')
        recogniser.predict.assert_not_called()
        self.assertIn('(32, 82, 50, 70)', lines[0])


if __name__ == '__main__':
    unittest.main()
