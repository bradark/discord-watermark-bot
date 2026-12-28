"""
Test for image processing functionality
"""

import base64
import io
import os
import unittest
from unittest.mock import patch

from PIL import Image

from src.utils.config import PROJECT_ROOT
from src.utils.image_processor import ImageProcessor

WATERMARK = str(PROJECT_ROOT / 'assets' / 'watermark.png')


def encode(image, image_format='PNG'):
    output = io.BytesIO()
    image.save(output, format=image_format)
    return output.getvalue()


def noise(width, height):
    """An image that compresses badly"""
    return Image.frombytes('RGB', (width, height), os.urandom(width * height * 3))


class TestImageProcessor(unittest.TestCase):
    """Test cases for ImageProcessor"""

    def setUp(self):
        self.text = ImageProcessor(watermark_text="TEST WATERMARK")
        self.image = ImageProcessor(WATERMARK)
        self.photo = encode(Image.new('RGB', (400, 400), 'red'))

    def open(self, result):
        image = Image.open(result)
        image.load()
        return image

    def test_is_valid_image(self):
        self.assertTrue(self.text.is_valid_image(self.photo))
        self.assertFalse(self.text.is_valid_image(b"not an image"))

    def test_image_watermark_covers_the_whole_image(self):
        result = self.open(self.image.add_watermark(self.photo, spacing=0, max_watermark_size_ratio=0.4))
        self.assertEqual((result.format, result.size), ('JPEG', (400, 400)))
        for box in [(0, 0, 200, 200), (200, 0, 400, 200), (0, 200, 200, 400), (200, 200, 400, 400)]:
            self.assertGreater(len(result.crop(box).getcolors(40000)), 10)

    def test_text_watermark_is_in_the_corner(self):
        result = self.open(self.text.add_watermark(self.photo))
        self.assertLess(len(result.crop((0, 0, 200, 200)).getcolors(40000)), 3)
        self.assertGreater(len(result.crop((200, 200, 400, 400)).getcolors(40000)), 10)

    def test_opacity_and_spacing_change_the_result(self):
        base = self.image.add_watermark(self.photo).getvalue()
        self.assertNotEqual(base, self.image.add_watermark(self.photo, opacity=255).getvalue())
        self.assertNotEqual(base, self.image.add_watermark(self.photo, spacing=5).getvalue())

    def test_watermark_from_base64(self):
        with open(WATERMARK, 'rb') as file:
            encoded = base64.b64encode(file.read()).decode()
        processor = ImageProcessor('missing.png', watermark_image_base64=encoded)
        self.assertEqual(
            processor.add_watermark(self.photo).getvalue(), self.image.add_watermark(self.photo).getvalue()
        )

    def test_unusable_watermark_falls_back_to_text(self):
        expected = ImageProcessor().add_watermark(self.photo).getvalue()
        for settings in ({'watermark_image_path': 'missing.png'}, {'watermark_image_base64': 'bm90IGFuIGltYWdl'}):
            with self.subTest(settings), self.assertLogs('src.utils.image_processor', 'ERROR') as logs:
                processor = ImageProcessor(**settings)
            self.assertIn('Using the text watermark instead', logs.output[0])
            self.assertEqual(processor.add_watermark(self.photo).getvalue(), expected)

    def test_input_formats(self):
        for mode, image_format in [('RGBA', 'PNG'), ('P', 'GIF'), ('L', 'JPEG'), ('RGB', 'WEBP'), ('RGB', 'BMP')]:
            with self.subTest(mode=mode, format=image_format):
                photo = encode(Image.new(mode, (300, 200)), image_format)
                self.assertEqual(self.open(self.image.add_watermark(photo)).size, (300, 200))

    def test_compresses_to_the_size_limit(self):
        photo = encode(noise(600, 600))
        for limit_mb in (0.2, 0.02, 0.002):
            with self.subTest(limit_mb):
                result = self.image.add_watermark(photo, max_file_size_mb=limit_mb)
                self.assertLessEqual(len(result.getvalue()), limit_mb * 1024 * 1024)
                self.assertIsNotNone(self.open(result))

    def test_impossible_size_limit_returns_error_image(self):
        self.assertEqual(self.open(self.image.add_watermark(self.photo, max_file_size_mb=0)).size, (800, 600))

    def test_more_than_four_megapixels_is_shrunk(self):
        width, height = self.open(self.image.add_watermark(encode(Image.new('RGB', (3000, 2000))))).size
        self.assertLessEqual(width * height, 4000000)

    def test_very_large_files_are_shrunk_first(self):
        photo = encode(noise(2400, 2400).convert('RGBA'))
        self.assertGreater(len(photo), 15 * 1024 * 1024)
        self.assertLess(max(self.open(self.image.add_watermark(photo)).size), 2048)

    def test_preprocessing_handles_palette_images(self):
        result = self.image._preprocess_large_image(encode(Image.new('P', (100, 100))))
        self.assertEqual(Image.open(io.BytesIO(result)).size, (70, 70))

    def test_preprocessing_failure_returns_placeholder(self):
        result = self.image._preprocess_large_image(b'not an image')
        self.assertEqual(Image.open(io.BytesIO(result)).size, (800, 600))

    def test_failures_return_error_image(self):
        self.assertEqual(self.open(self.image.add_watermark(b'not an image')).size, (800, 600))
        for method in ('_add_image_watermark', '_compress_image'):
            with self.subTest(method), patch.object(self.image, method, side_effect=ValueError('bad')):
                self.assertEqual(self.open(self.image.add_watermark(self.photo)).size, (800, 600))

    def test_jpeg_save_failure_is_not_fatal(self):
        with patch.object(Image.Image, 'save', side_effect=OSError('encoder error')):
            self.assertIsNone(self.image._save_jpeg(Image.new('RGB', (10, 10)), 75, 1000))


if __name__ == '__main__':
    unittest.main()
