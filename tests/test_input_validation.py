import json
import tempfile
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from main import load_config, load_stories


class InputValidationTests(unittest.TestCase):
    def test_loads_example_config(self):
        root = Path(__file__).resolve().parents[1]
        config = load_config(root / 'config.yaml')
        self.assertEqual(config['width'], 1080)

    def test_rejects_invalid_video_dimensions(self):
        root = Path(__file__).resolve().parents[1]
        source = (root / 'config.yaml').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.yaml'
            path.write_text(source.replace('width: 1080', 'width: 99999'), encoding='utf-8')
            with self.assertRaises(ValueError):
                load_config(path)

    def test_rejects_too_many_stories(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stories.json'
            path.write_text(json.dumps([{'title': 't', 'body': 'b'}] * 101), encoding='utf-8')
            with self.assertRaises(ValueError):
                load_stories(path)

    def test_rejects_story_missing_body(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stories.json'
            path.write_text(json.dumps([{'title': 'title'}]), encoding='utf-8')
            with self.assertRaises(ValueError):
                load_stories(path)

    def test_rejects_overlong_title(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stories.json'
            path.write_text(json.dumps([{'title': 'x' * 301, 'body': 'text'}]), encoding='utf-8')
            with self.assertRaises(ValueError):
                load_stories(path)


if __name__ == '__main__':
    unittest.main()
