import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from paddle_ocr import SubinPaddleOCR


class TwoLineFallbackTests(unittest.TestCase):
    def test_merges_only_complete_rows_with_matching_suffix(self):
        reader = object.__new__(SubinPaddleOCR)
        reader.robust = False

        def result(raw, name):
            return {'plate_text': raw, 'raw_text': raw, 'format_valid': False,
                    'ocr_confidence': 0.9, 'preprocessing': name, 'regions': [],
                    'ocr_time_ms': 0, 'method': 'recognition'}

        reader._run_pipeline = lambda image, name: result('가1840', name)
        reader._run_recognition = lambda image, name: result(
            {'top_line': '서울0', 'bottom_line': '가1840'}.get(name, '가1840'), name)
        reading = reader.recognize(np.zeros((160, 270, 3), dtype=np.uint8))
        self.assertEqual(reading['plate_text'], '서울0가1840')
        self.assertTrue(reading['format_valid'])
        self.assertEqual(reading['method'], 'split')

        reader._run_recognition = lambda image, name: result(
            {'top_line': '서울', 'bottom_line': '가1840'}.get(name, '가1840'), name)
        self.assertFalse(reader.recognize(np.zeros((160, 270, 3), dtype=np.uint8))['format_valid'])


if __name__ == '__main__':
    unittest.main()
