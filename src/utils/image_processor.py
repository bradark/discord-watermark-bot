"""
Image processing utilities for watermarking
"""

import io
import os
import gc
import psutil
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
                self.logger.error(f"Warning: Could not load watermark image {watermark_image_path}: {e}")
                self._watermark_image = None
    
    def _log_memory_usage(self, stage: str):
        """Log current memory usage for debugging large images"""
        try:
            process = psutil.Process(os.getpid())
            memory_mb = process.memory_info().rss / 1024 / 1024
            self.logger.info(f"Memory usage at {stage}: {memory_mb:.1f}MB")
            
            # AWS-specific memory monitoring
            aws_deployment = os.getenv('AWS_DEPLOYMENT', 'false').lower() == 'true'
            if aws_deployment and memory_mb > 800:  # 80% of 1GB limit
                self.logger.warning(f"High memory usage on AWS: {memory_mb:.1f}MB")
                # Force garbage collection
                gc.collect()
                
        except Exception:
            # Don't crash if psutil fails
            pass
    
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
    
    def add_watermark(self, image_bytes: bytes, opacity: int = 128, spacing: int = 50, max_watermark_size_ratio: float = 0.15, max_file_size_mb: float = 3.0) -> io.BytesIO:
        """
        Add a watermark to an image (either image-based or text-based) with compression
        
        Args:
            image_bytes: Original image as bytes
            opacity: Watermark opacity (0-255)
            spacing: Spacing between repeated watermarks (for image watermarks)
            max_watermark_size_ratio: Maximum size of watermark relative to image (0.1 = 10%)
            max_file_size_mb: Maximum file size in MB (Discord webhook limit is 25MB, we use 3MB for safety)
            
        Returns:
            BytesIO object containing the watermarked and compressed image
        """
        try:
            # Check initial file size
            input_size_mb = len(image_bytes) / (1024 * 1024)
            self.logger.info(f'Processing image: {input_size_mb:.2f}MB input')
            self._log_memory_usage("start processing")
            
            # AWS-specific hard limits to prevent crashes
            aws_deployment = os.getenv('AWS_DEPLOYMENT', 'false').lower() == 'true'
            max_processing_mb = float(os.getenv('MAX_PROCESSING_SIZE_MB', '50'))
            
            if aws_deployment and input_size_mb > max_processing_mb:
                self.logger.error(f'Image too large for AWS processing: {input_size_mb:.2f}MB > {max_processing_mb}MB')
                return self._create_error_image(f"Image too large for AWS: {input_size_mb:.1f}MB")
            
            # Standard hard limit to prevent crashes
            if input_size_mb > 80:  # 80MB hard limit
                self.logger.error(f'Image too large: {input_size_mb:.2f}MB (limit: 80MB)')
                return self._create_error_image(f"Image too large: {input_size_mb:.1f}MB")
            
            # If input is extremely large (>15MB), pre-process it aggressively
            if input_size_mb > 15:
                self.logger.warning(f'Large input image ({input_size_mb:.2f}MB), pre-processing...')
                try:
                    image_bytes = self._preprocess_large_image(image_bytes)
                    new_size_mb = len(image_bytes) / (1024 * 1024)
                    self.logger.info(f'Pre-processed to {new_size_mb:.2f}MB')
                    self._log_memory_usage("after pre-processing")
                except Exception as e:
                    self.logger.error(f'Pre-processing failed: {str(e)}')
                    return self._create_error_image(f"Pre-processing failed: {str(e)}")
            
            # Step 1: Safely open the image
            self.logger.info("Opening image with PIL...")
            try:
                image = Image.open(io.BytesIO(image_bytes))
                # Force load the image data
                image.load()
                self._log_memory_usage("after image open")
            except Exception as e:
                self.logger.error(f'Failed to open image: {str(e)}')
                return self._create_error_image(f"Could not open image: {str(e)}")
            
            # Log image dimensions
            self.logger.info(f'Image dimensions: {image.size[0]}x{image.size[1]}, mode: {image.mode}')
            
            # Force garbage collection after opening large image
            if input_size_mb > 10:
                gc.collect()
                self._log_memory_usage("after GC")
            
            # Step 2: Convert to RGBA if not already
            try:
                if image.mode != 'RGBA':
                    self.logger.info(f'Converting from {image.mode} to RGBA')
                    image = image.convert('RGBA')
                    if input_size_mb > 10:
                        gc.collect()
                        self._log_memory_usage("after RGBA conversion")
            except Exception as e:
                self.logger.error(f'Failed to convert to RGBA: {str(e)}')
                return self._create_error_image(f"Color conversion failed: {str(e)}")
            
            # Step 3: Apply watermark
            try:
                self.logger.info("Applying watermark...")
                self._log_memory_usage("before watermark")
                
                if self._watermark_image:
                    # Use image-based watermark
                    watermarked = self._add_image_watermark(image, opacity, spacing, max_watermark_size_ratio)
                else:
                    # Fall back to text-based watermark
                    watermarked = self._add_text_watermark(image, opacity)
                
                self._log_memory_usage("after watermark")
                
                # Clean up original image
                del image
                gc.collect()
                
            except Exception as e:
                self.logger.error(f'Watermarking failed: {str(e)}')
                return self._create_error_image(f"Watermarking failed: {str(e)}")
            
            # Step 4: Convert back to RGB if needed (for JPEG output)
            try:
                if watermarked.mode == 'RGBA':
                    self.logger.info("Converting to RGB for compression")
                    rgb_image = Image.new('RGB', watermarked.size, (255, 255, 255))
                    rgb_image.paste(watermarked, mask=watermarked.split()[-1])
                    del watermarked
                    watermarked = rgb_image
                    gc.collect()
                    self._log_memory_usage("after RGB conversion")
            except Exception as e:
                self.logger.error(f'RGB conversion failed: {str(e)}')
                return self._create_error_image(f"RGB conversion failed: {str(e)}")
            
            # Step 5: Compress the image to meet Discord's file size limits
            try:
                self.logger.info("Starting compression...")
                result = self._compress_image(watermarked, max_file_size_mb)
                
                # Final cleanup
                del watermarked
                gc.collect()
                self._log_memory_usage("processing complete")
                
                return result
                
            except Exception as e:
                self.logger.error(f'Compression failed: {str(e)}')
                return self._create_error_image(f"Compression failed: {str(e)}")
            
        except Exception as e:
            self.logger.error(f'Critical error processing image: {str(e)}')
            # Force cleanup on any error
            gc.collect()
            self._log_memory_usage("after error cleanup")
            return self._create_error_image(f"Processing error: {str(e)}")
    
    def _preprocess_large_image(self, image_bytes: bytes) -> bytes:
        """
        Pre-process very large images to reduce memory usage before watermarking
        
        Args:
            image_bytes: Original large image bytes
            
        Returns:
            Smaller image bytes
        """
        try:
            # Open image and get dimensions without loading full image into memory
            image = Image.open(io.BytesIO(image_bytes))
            original_size = image.size
            original_mode = image.mode
            
            self.logger.info(f'Pre-processing {original_size[0]}x{original_size[1]} {original_mode} image')
            
            # Calculate aggressive resize for very large images
            max_dimension = 2048  # Limit to 2048px max dimension for large files
            max_pixels = 2048 * 2048  # 4 megapixels max
            
            current_pixels = original_size[0] * original_size[1]
            
            # Choose the more aggressive resize option
            dimension_ratio = max_dimension / max(original_size)
            pixel_ratio = (max_pixels / current_pixels) ** 0.5
            resize_ratio = min(dimension_ratio, pixel_ratio, 0.7)  # Never larger than 70% of original
            
            new_size = (int(original_size[0] * resize_ratio), int(original_size[1] * resize_ratio))
            
            self.logger.info(f'Pre-resizing from {original_size} to {new_size} (ratio: {resize_ratio:.2f})')
            
            # Resize with high-quality resampling
            image = image.resize(new_size, Image.Resampling.LANCZOS)
            
            # Convert to RGB for JPEG compression if needed
            if image.mode in ('RGBA', 'LA', 'P'):
                self.logger.info(f'Converting from {image.mode} to RGB')
                rgb_image = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                if image.mode in ('RGBA', 'LA'):
                    rgb_image.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                image = rgb_image
            
            # Save with aggressive compression to reduce memory footprint
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=85, optimize=True, progressive=True)
            
            result_size_mb = output.tell() / (1024 * 1024)
            self.logger.info(f'Pre-processed result: {result_size_mb:.2f}MB')
            
            return output.getvalue()
            
        except Exception as e:
            self.logger.error(f'Error in pre-processing: {str(e)}')
            # If pre-processing fails completely, create a safe fallback
            try:
                # Create a minimal safe image
                safe_image = Image.new('RGB', (800, 600), (200, 200, 200))
                draw = ImageDraw.Draw(safe_image)
                draw.text((50, 250), "Original image too large", fill=(0, 0, 0))
                draw.text((50, 300), "Created placeholder", fill=(0, 0, 0))
                
                output = io.BytesIO()
                safe_image.save(output, format='JPEG', quality=70)
                return output.getvalue()
            except:
                # Ultimate fallback - return original bytes (will likely still crash, but we tried)
                return image_bytes
    
    def _create_error_image(self, error_message: str) -> io.BytesIO:
        """
        Create a simple error image when processing fails
        
        Args:
            error_message: Error message to display
            
        Returns:
            BytesIO containing error image
        """
        try:
            # Create a simple 800x600 error image
            image = Image.new('RGB', (800, 600), (255, 200, 200))  # Light red background
            draw = ImageDraw.Draw(image)
            
            # Add error text
            try:
                font = ImageFont.truetype("arial.ttf", 24)
            except:
                font = ImageFont.load_default()
            
            # Draw error message
            draw.text((50, 250), "Image Processing Error", fill=(255, 0, 0), font=font)
            draw.text((50, 300), error_message[:50], fill=(0, 0, 0), font=font)
            
            # Save as small JPEG
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=70)
            output.seek(0)
            
            return output
            
        except Exception:
            # Ultimate fallback - return minimal valid image
            minimal = Image.new('RGB', (100, 100), (255, 0, 0))
            output = io.BytesIO()
            minimal.save(output, format='JPEG', quality=50)
            output.seek(0)
            return output
    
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
        Compress image to meet Discord file size limits with aggressive compression and memory management
        
        Args:
            image: PIL Image to compress
            max_file_size_mb: Maximum file size in MB
            
        Returns:
            BytesIO object containing compressed image
        """
        try:
            max_file_size_bytes = int(max_file_size_mb * 1024 * 1024)
            
            # Log initial image info
            self.logger.info(f'Starting compression for {image.size[0]}x{image.size[1]} image, target: {max_file_size_mb}MB')
            
            # Start with aggressive resizing for very large images
            original_size = image.size
            current_image = image.copy()
            
            # If image is extremely large, resize it down immediately
            max_pixels = 4000000  # 4 megapixels
            current_pixels = current_image.size[0] * current_image.size[1]
            
            if current_pixels > max_pixels:
                ratio = (max_pixels / current_pixels) ** 0.5
                new_size = (int(original_size[0] * ratio), int(original_size[1] * ratio))
                current_image = image.resize(new_size, Image.Resampling.LANCZOS)
                self.logger.info(f'Pre-resized image from {original_size} to {new_size} ({current_pixels:,} -> {new_size[0]*new_size[1]:,} pixels)')
            
            # Try JPEG with aggressive compression first (most efficient)
            qualities = [75, 60, 45, 30, 20, 15, 10, 5]
            
            for quality in qualities:
                try:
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
                        
                except Exception as e:
                    self.logger.warning(f'Failed at quality {quality}: {str(e)}')
                    continue
            
            # If still too large, progressively resize further
            resize_steps = [0.8, 0.6, 0.5, 0.4, 0.3, 0.25, 0.2]
            
            for resize_factor in resize_steps:
                try:
                    new_size = (int(original_size[0] * resize_factor), int(original_size[1] * resize_factor))
                    if min(new_size) < 50:  # Don't go too small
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
                    for quality in [50, 30, 20, 10, 5]:
                        try:
                            output = io.BytesIO()
                            resized_image.save(output, format='JPEG', quality=quality, optimize=True, progressive=True)
                            
                            file_size_mb = output.tell() / (1024 * 1024)
                            self.logger.info(f'Resize {resize_factor:.1f}, Quality {quality}: {file_size_mb:.2f}MB')
                            
                            if output.tell() <= max_file_size_bytes:
                                output.seek(0)
                                return output
                                
                        except Exception as e:
                            self.logger.warning(f'Failed at resize {resize_factor}, quality {quality}: {str(e)}')
                            continue
                            
                except Exception as e:
                    self.logger.warning(f'Failed at resize factor {resize_factor}: {str(e)}')
                    continue
            
            # Ultimate fallback - very small image with lowest quality
            self.logger.warning('Using ultimate fallback compression')
            fallback_sizes = [(400, 300), (200, 150), (100, 75)]
            
            for fallback_size in fallback_sizes:
                try:
                    final_image = image.resize(fallback_size, Image.Resampling.LANCZOS)
                    
                    if final_image.mode in ('RGBA', 'LA', 'P'):
                        rgb_image = Image.new('RGB', final_image.size, (255, 255, 255))
                        if final_image.mode == 'P':
                            final_image = final_image.convert('RGBA')
                        if final_image.mode in ('RGBA', 'LA'):
                            rgb_image.paste(final_image, mask=final_image.split()[-1] if final_image.mode == 'RGBA' else None)
                        final_image = rgb_image
                    
                    output = io.BytesIO()
                    final_image.save(output, format='JPEG', quality=5, optimize=True)
                    
                    file_size_mb = output.tell() / (1024 * 1024)
                    self.logger.warning(f'Fallback compression: {file_size_mb:.2f}MB at {fallback_size}')
                    
                    if output.tell() <= max_file_size_bytes:
                        output.seek(0)
                        return output
                        
                except Exception as e:
                    self.logger.error(f'Fallback failed at {fallback_size}: {str(e)}')
                    continue
            
            # If everything fails, create minimal image
            self.logger.error('All compression attempts failed, creating minimal image')
            return self._create_error_image("Image too large to compress")
            
        except Exception as e:
            self.logger.error(f'Compression error: {str(e)}')
            return self._create_error_image(f"Compression failed: {str(e)}")
    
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
