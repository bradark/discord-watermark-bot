#!/usr/bin/env python3
"""
Demonstration script showing complete watermark coverage
"""

import sys
import os
from PIL import Image, ImageDraw
import io

# Add src to path
sys.path.insert(0, 'src')
from utils.image_processor import ImageProcessor


def create_demo_image():
    """Create a demonstration showing complete watermark coverage"""
    print("🎨 Creating watermark coverage demonstration...")
    
    # Load the image processor
    processor = ImageProcessor(watermark_image_path='assets/watermark.png')
    
    if not processor._watermark_image:
        print("❌ Watermark image not found at assets/watermark.png")
        return
    
    print(f"✅ Loaded watermark: {processor._watermark_image.size}")
    
    # Create a test image with visible grid to show coverage
    width, height = 800, 600
    test_image = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(test_image)
    
    # Draw a grid pattern to make coverage visible
    grid_size = 50
    for x in range(0, width, grid_size):
        draw.line([(x, 0), (x, height)], fill='lightgray', width=1)
    for y in range(0, height, grid_size):
        draw.line([(0, y), (width, y)], fill='lightgray', width=1)
    
    # Add some colored regions to test visibility
    draw.rectangle([100, 100, 300, 250], fill='lightblue')
    draw.rectangle([400, 200, 600, 400], fill='lightcoral')
    draw.rectangle([200, 350, 500, 500], fill='lightgreen')
    
    # Convert to bytes
    img_bytes = io.BytesIO()
    test_image.save(img_bytes, format='PNG')
    img_bytes = img_bytes.getvalue()
    
    # Apply watermark with different spacing settings
    spacings = [20, 40, 60]
    
    for spacing in spacings:
        result = processor.add_watermark(img_bytes, opacity=130, spacing=spacing)
        
        # Save result
        result.seek(0)
        output = Image.open(result)
        filename = f'demo_complete_coverage_spacing_{spacing}.png'
        output.save(filename)
        
        print(f"✅ Created {filename} (spacing: {spacing}px)")
    
    print("\n🎉 Demonstration complete!")
    print("The generated images show watermarks covering the ENTIRE width and height:")
    print("- demo_complete_coverage_spacing_20.png (dense coverage)")
    print("- demo_complete_coverage_spacing_40.png (medium coverage)")
    print("- demo_complete_coverage_spacing_60.png (sparse coverage)")
    print("\nNotice how the watermarks extend to all edges and cover every part of the image!")


if __name__ == "__main__":
    create_demo_image()
