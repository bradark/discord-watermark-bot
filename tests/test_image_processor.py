"""
Test for image processing functionality
"""

import unittest
import io
from PIL import Image
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.image_processor import ImageProcessor


class TestImageProcessor(unittest.TestCase):
    """Test cases for ImageProcessor"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.processor_text = ImageProcessor(watermark_text="TEST WATERMARK")
        self.processor_image = ImageProcessor(watermark_image_path="assets/watermark.png", watermark_text="TEST WATERMARK")
        
        # Create a simple test image
        self.test_image = Image.new('RGB', (400, 400), color='red')
        self.test_image_bytes = io.BytesIO()
        self.test_image.save(self.test_image_bytes, format='PNG')
        self.test_image_bytes = self.test_image_bytes.getvalue()
    
    def test_is_valid_image(self):
        """Test image validation"""
        # Valid image
        self.assertTrue(self.processor_text.is_valid_image(self.test_image_bytes))
        self.assertTrue(self.processor_image.is_valid_image(self.test_image_bytes))
        
        # Invalid image data
        self.assertFalse(self.processor_text.is_valid_image(b"not an image"))
        self.assertFalse(self.processor_image.is_valid_image(b"not an image"))
    
    def test_add_text_watermark(self):
        """Test text watermark addition"""
        result = self.processor_text.add_watermark(self.test_image_bytes)
        
        # Should return BytesIO object
        self.assertIsInstance(result, io.BytesIO)
        
        # Should be valid image data
        result.seek(0)
        watermarked_bytes = result.getvalue()
        self.assertTrue(self.processor_text.is_valid_image(watermarked_bytes))
        
        # Watermarked image should be different from original
        self.assertNotEqual(watermarked_bytes, self.test_image_bytes)
    
    def test_add_image_watermark(self):
        """Test image watermark addition"""
        result = self.processor_image.add_watermark(self.test_image_bytes, spacing=30)
        
        # Should return BytesIO object
        self.assertIsInstance(result, io.BytesIO)
        
        # Should be valid image data
        result.seek(0)
        watermarked_bytes = result.getvalue()
        self.assertTrue(self.processor_image.is_valid_image(watermarked_bytes))
        
        # Watermarked image should be different from original
        self.assertNotEqual(watermarked_bytes, self.test_image_bytes)
    
    def test_watermark_with_different_opacity(self):
        """Test watermark with different opacity values"""
        result1 = self.processor_text.add_watermark(self.test_image_bytes, opacity=50)
        result2 = self.processor_text.add_watermark(self.test_image_bytes, opacity=200)
        
        # Both should be valid
        self.assertIsInstance(result1, io.BytesIO)
        self.assertIsInstance(result2, io.BytesIO)
        
        # Should produce different results
        result1.seek(0)
        result2.seek(0)
        self.assertNotEqual(result1.getvalue(), result2.getvalue())
    
    def test_watermark_with_different_spacing(self):
        """Test image watermark with different spacing values"""
        if self.processor_image._watermark_image:  # Only test if watermark image exists
            result1 = self.processor_image.add_watermark(self.test_image_bytes, spacing=20)
            result2 = self.processor_image.add_watermark(self.test_image_bytes, spacing=80)
            
            # Both should be valid
            self.assertIsInstance(result1, io.BytesIO)
            self.assertIsInstance(result2, io.BytesIO)
            
            # Should produce different results
            result1.seek(0)
            result2.seek(0)
            self.assertNotEqual(result1.getvalue(), result2.getvalue())


if __name__ == '__main__':
    unittest.main()
