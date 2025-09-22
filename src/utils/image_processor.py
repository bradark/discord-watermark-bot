"""
Image processing utilities for watermarking
"""

import io
import os
import logging
from PIL import Image, ImageDraw, ImageFont
from typing import Tuple, Optional, Union


class ImageProcessor:
    """Handles image processing operations including watermarking"""
    
    def __init__(self, watermark_image_path: Optional[str] = None, watermark_text: str = "WATERMARK BOT"):
        self.watermark_text = watermark_text
        self.watermark_image_path = watermark_image_path
        self._watermark_image = None
        self.logger = logging.getLogger(__name__)
        
        # Load watermark image if path is provided
        if watermark_image_path and os.path.exists(watermark_image_path):
            try:
                self._watermark_image = Image.open(watermark_image_path).convert('RGBA')
            except Exception as e:
                print(f"Warning: Could not load watermark image {watermark_image_path}: {e}")
                self._watermark_image = None
    
    def _resize_watermark_for_image(self, watermark: Image.Image, target_image: Image.Image, max_size_ratio: float = 0.15) -> Image.Image:
        """
        Resize watermark to be appropriately sized for the target image
        
        Args:
            watermark: Original watermark image
            target_image: The image being watermarked
            max_size_ratio: Maximum ratio of watermark to image size (0.1 = 10%)
            
        Returns:
            Resized watermark image
        """
        img_width, img_height = target_image.size
        wm_width, wm_height = watermark.size
        
        # Calculate maximum allowed dimensions
        max_width = int(img_width * max_size_ratio)
        max_height = int(img_height * max_size_ratio)
        
        # Calculate scaling factor to fit within max dimensions
        width_ratio = max_width / wm_width
        height_ratio = max_height / wm_height
        scale_factor = min(width_ratio, height_ratio, 1.0)  # Don't upscale
        
        if scale_factor < 1.0:
            new_width = int(wm_width * scale_factor)
            new_height = int(wm_height * scale_factor)
            return watermark.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        return watermark
    
    def add_watermark(self, image_bytes: bytes, opacity: int = 128, spacing: int = 50, max_watermark_size_ratio: float = 0.15, max_file_size_mb: float = 8.0) -> io.BytesIO:
        """
        Add a watermark to an image (either image-based or text-based) with compression
        
        Args:
            image_bytes: Original image as bytes
            opacity: Watermark opacity (0-255)
            spacing: Spacing between repeated watermarks (for image watermarks)
            max_watermark_size_ratio: Maximum size of watermark relative to image (0.1 = 10%)
            max_file_size_mb: Maximum file size in MB (Discord webhook limit is 25MB, we use 8MB for safety)
            
        Returns:
            BytesIO object containing the watermarked and compressed image
        """
        # Open the image
        image = Image.open(io.BytesIO(image_bytes))
        
        # Convert to RGBA if not already
        if image.mode != 'RGBA':
            image = image.convert('RGBA')
        
        if self._watermark_image:
            # Use image-based watermark
            watermarked = self._add_image_watermark(image, opacity, spacing, max_watermark_size_ratio)
        else:
            # Fall back to text-based watermark
            watermarked = self._add_text_watermark(image, opacity)
        
        # Convert back to RGB if needed (for JPEG output)
        if watermarked.mode == 'RGBA':
            rgb_image = Image.new('RGB', watermarked.size, (255, 255, 255))
            rgb_image.paste(watermarked, mask=watermarked.split()[-1])
            watermarked = rgb_image
        
        # Compress the image to meet Discord's file size limits
        return self._compress_image(watermarked, max_file_size_mb)
    
    def _add_image_watermark(self, image: Image.Image, opacity: int, spacing: int, max_size_ratio: float = 0.15) -> Image.Image:
        """
        Add a repeating image watermark across the entire image with complete coverage
        
        Args:
            image: Original image
            opacity: Watermark opacity (0-255)
            spacing: Spacing between watermarks
            max_size_ratio: Maximum watermark size as ratio of image size
            
        Returns:
            Image with tiled watermark covering entire surface
        """
        img_width, img_height = image.size
        
        # Resize watermark to appropriate size for this image
        watermark = self._resize_watermark_for_image(self._watermark_image, image, max_size_ratio)
        
        # Adjust watermark opacity
        if opacity < 255:
            # Create a new watermark with adjusted opacity
            watermark_with_alpha = Image.new('RGBA', watermark.size, (0, 0, 0, 0))
            for x in range(watermark.width):
                for y in range(watermark.height):
                    r, g, b, a = watermark.getpixel((x, y))
                    new_alpha = int(a * (opacity / 255.0))
                    watermark_with_alpha.putpixel((x, y), (r, g, b, new_alpha))
            watermark = watermark_with_alpha
        
        # Create overlay for the entire image
        overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
        
        # Calculate watermark dimensions (now resized)
        wm_width, wm_height = watermark.size
        
        # Calculate step size (watermark size + spacing)
        # Ensure minimum spacing to prevent watermarks from overlapping too much
        min_spacing = max(5, spacing // 4)  # At least 5px or 1/4 of requested spacing
        step_x = wm_width + max(min_spacing, spacing)
        step_y = wm_height + max(min_spacing, spacing)
        
        # Start from negative positions to ensure complete edge coverage
        start_x = -(step_x)
        start_y = -(step_y)
        
        # Calculate end positions that go beyond the image boundaries
        end_x = img_width + step_x
        end_y = img_height + step_y
        
        # Tile the watermark across the entire image with complete coverage
        row = 0
        y = start_y
        while y < end_y:
            col = 0
            x = start_x
            
            # Add offset for alternating rows (brick pattern for better coverage)
            row_offset = (step_x // 2) if row % 2 == 1 else 0
            
            while x < end_x:
                # Calculate actual position with row offset
                actual_x = x + row_offset
                
                # Paste watermark (PIL automatically clips to image boundaries)
                overlay.paste(watermark, (actual_x, y), watermark)
                
                x += step_x
                col += 1
            
            y += step_y
            row += 1
        
        # Composite the overlay onto the original image
        return Image.alpha_composite(image, overlay)
    
    def _add_text_watermark(self, image: Image.Image, opacity: int) -> Image.Image:
        """
        Add a text watermark (fallback method)
        
        Args:
            image: Original image
            opacity: Watermark opacity (0-255)
            
        Returns:
            Image with text watermark
        """
        # Create a transparent overlay
        overlay = Image.new('RGBA', image.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        
        # Calculate watermark position and size
        img_width, img_height = image.size
        font_size = max(20, min(img_width, img_height) // 20)
        
        try:
            # Try to use a better font if available
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            # Fall back to default font
            font = ImageFont.load_default()
        
        # Get text bounding box
        bbox = draw.textbbox((0, 0), self.watermark_text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Position watermark in bottom right corner with padding
        padding = 20
        x = img_width - text_width - padding
        y = img_height - text_height - padding
        
        # Draw the watermark with semi-transparent background
        bg_padding = 10
        draw.rectangle([
            x - bg_padding, 
            y - bg_padding, 
            x + text_width + bg_padding, 
            y + text_height + bg_padding
        ], fill=(0, 0, 0, opacity // 2))
        
        # Draw the text
        draw.text((x, y), self.watermark_text, fill=(255, 255, 255, opacity), font=font)
        
        # Composite the overlay onto the original image
        return Image.alpha_composite(image, overlay)
    
    def _compress_image(self, image: Image.Image, max_file_size_mb: float = 3.0) -> io.BytesIO:
        """
        Compress image to meet Discord file size limits with aggressive compression
        
        Args:
            image: PIL Image to compress
            max_file_size_mb: Maximum file size in MB
            
        Returns:
            BytesIO object containing compressed image
        """
        max_file_size_bytes = int(max_file_size_mb * 1024 * 1024)
        
        # Start with aggressive resizing for very large images
        original_size = image.size
        current_image = image.copy()
        
        # If image is very large, resize it down immediately
        max_dimension = 1920  # Start with 1920px max dimension
        if max(current_image.size) > max_dimension:
            ratio = max_dimension / max(current_image.size)
            new_size = (int(original_size[0] * ratio), int(original_size[1] * ratio))
            current_image = image.resize(new_size, Image.Resampling.LANCZOS)
            self.logger.info(f'Pre-resized image from {original_size} to {new_size}')
        
        # Try JPEG with aggressive compression first (most efficient)
        qualities = [85, 75, 65, 55, 45, 35, 25, 20, 15, 10]
        
        for quality in qualities:
            output = io.BytesIO()
            
            # Convert to RGB for JPEG if needed
            jpeg_image = current_image
            if current_image.mode in ('RGBA', 'LA', 'P'):
                rgb_image = Image.new('RGB', current_image.size, (255, 255, 255))
                if current_image.mode == 'P':
                    current_image = current_image.convert('RGBA')
                if current_image.mode in ('RGBA', 'LA'):
                    rgb_image.paste(current_image, mask=current_image.split()[-1] if current_image.mode == 'RGBA' else None)
                jpeg_image = rgb_image
            
            jpeg_image.save(output, format='JPEG', quality=quality, optimize=True, progressive=True)
            
            file_size_mb = output.tell() / (1024 * 1024)
            self.logger.info(f'JPEG quality {quality}: {file_size_mb:.2f}MB')
            
            if output.tell() <= max_file_size_bytes:
                output.seek(0)
                return output
        
        # If still too large, progressively resize further
        resize_steps = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3]
        
        for resize_factor in resize_steps:
            new_size = (int(original_size[0] * resize_factor), int(original_size[1] * resize_factor))
            if min(new_size) < 100:  # Don't go too small
                break
                
            resized_image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            # Convert to RGB for JPEG
            if resized_image.mode in ('RGBA', 'LA', 'P'):
                rgb_image = Image.new('RGB', resized_image.size, (255, 255, 255))
                if resized_image.mode == 'P':
                    resized_image = resized_image.convert('RGBA')
                if resized_image.mode in ('RGBA', 'LA'):
                    rgb_image.paste(resized_image, mask=resized_image.split()[-1] if resized_image.mode == 'RGBA' else None)
                resized_image = rgb_image
            
            # Try multiple quality levels for this size
            for quality in [60, 45, 30, 20, 15]:
                output = io.BytesIO()
                resized_image.save(output, format='JPEG', quality=quality, optimize=True, progressive=True)
                
                file_size_mb = output.tell() / (1024 * 1024)
                self.logger.info(f'Resize {resize_factor:.1f}, Quality {quality}: {file_size_mb:.2f}MB')
                
                if output.tell() <= max_file_size_bytes:
                    output.seek(0)
                    return output
        
        # Ultimate fallback - very small image with lowest quality
        final_size = (400, 300)  # Very small fallback
        final_image = image.resize(final_size, Image.Resampling.LANCZOS)
        
        if final_image.mode in ('RGBA', 'LA', 'P'):
            rgb_image = Image.new('RGB', final_image.size, (255, 255, 255))
            if final_image.mode == 'P':
                final_image = final_image.convert('RGBA')
            if final_image.mode in ('RGBA', 'LA'):
                rgb_image.paste(final_image, mask=final_image.split()[-1] if final_image.mode == 'RGBA' else None)
            final_image = rgb_image
        
        output = io.BytesIO()
        final_image.save(output, format='JPEG', quality=10, optimize=True)
        
        file_size_mb = output.tell() / (1024 * 1024)
        self.logger.warning(f'Using fallback compression: {file_size_mb:.2f}MB at {final_size}')
        
        output.seek(0)
        return output
    
    def is_valid_image(self, image_bytes: bytes) -> bool:
        """
        Check if the bytes represent a valid image
        
        Args:
            image_bytes: Image data as bytes
            
        Returns:
            True if valid image, False otherwise
        """
        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                img.verify()
            return True
        except Exception:
            return False
