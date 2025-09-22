#!/usr/bin/env python3
"""
Test script to verify watermark tiling coverage
"""

import sys
import os
from PIL import Image

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils.image_processor import ImageProcessor


def test_watermark_coverage():
    """Test that watermark covers entire image"""
    print("Testing watermark coverage...")
    
    # Create test images of different sizes
    test_sizes = [(400, 300), (600, 800), (1200, 800), (300, 300)]
    
    # Initialize processor with watermark image
    processor = ImageProcessor(watermark_image_path="assets/watermark.png")
    
    if not processor._watermark_image:
        print("❌ Watermark image not found. Please ensure assets/watermark.png exists.")
        return
    
    print(f"✅ Loaded watermark image: {processor._watermark_image.size}")
    
    for i, (width, height) in enumerate(test_sizes):
        print(f"\n🧪 Testing size {width}x{height}...")
        
        # Create a test image with a grid pattern to see coverage
        test_image = Image.new('RGB', (width, height), 'white')
        
        # Add a grid pattern to make it easier to see coverage
        for x in range(0, width, 50):
            for y in range(0, height, 50):
                # Alternate colors in checkerboard pattern
                color = 'lightgray' if (x//50 + y//50) % 2 == 0 else 'white'
                for dx in range(min(50, width-x)):
                    for dy in range(min(50, height-y)):
                        test_image.putpixel((x+dx, y+dy), (240, 240, 240) if color == 'lightgray' else (255, 255, 255))
        
        # Convert to bytes
        import io
        img_bytes = io.BytesIO()
        test_image.save(img_bytes, format='PNG')
        img_bytes = img_bytes.getvalue()
        
        # Apply watermark
        result = processor.add_watermark(img_bytes, opacity=128, spacing=30)
        
        # Save result
        result.seek(0)
        output_image = Image.open(result)
        output_image.save(f"test_output_{width}x{height}.png")
        
        print(f"✅ Saved watermarked image: test_output_{width}x{height}.png")
    
    print("\n🎉 Watermark coverage test complete!")
    print("Check the generated test_output_*.png files to verify coverage.")


if __name__ == "__main__":
    test_watermark_coverage()
