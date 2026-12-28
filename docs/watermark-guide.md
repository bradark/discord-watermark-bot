# Image Watermarking Guide

This guide explains how to use the image watermarking feature in Watermark Bot.

## Overview

The bot supports two types of watermarking:
1. **Image Watermarks** (Recommended) - Uses a custom image file that repeats across the entire image
2. **Text Watermarks** (Fallback) - Uses text-based watermarks if no image is provided

## Setting Up Image Watermarks

### 1. Create Your Watermark Image

Create a PNG image file for your watermark. Recommended specifications:
- **Format**: PNG with transparency (RGBA)
- **Size**: 100-300px wide, 30-100px tall (optimal for tiling)
- **Background**: Transparent or semi-transparent
- **Content**: Your logo, text, or brand mark

### 2. Place the Watermark File

Save your watermark image in the `assets/` folder:
```
discord-watermark-bot/
├── assets/
│   └── watermark.png  # Your custom watermark
```

### 3. Configure the Bot

Edit your `.env` file:
```env
# Watermark Configuration
WATERMARK_IMAGE_PATH=assets/watermark.png  # Path to your watermark image
WATERMARK_OPACITY=128                      # Opacity (0-255, 128 is semi-transparent)
WATERMARK_SPACING=50                       # Spacing between repeated watermarks
WATERMARK_TEXT=WATERMARK                   # Fallback text if image fails to load
```

## Configuration Options

### WATERMARK_IMAGE_PATH
- **Default**: none (the text watermark is used), `.env.example` sets `assets/watermark.png`
- **Description**: Path to your watermark image file, absolute or relative to the project folder
- **Supported formats**: PNG, JPEG, GIF, BMP, WebP (PNG with transparency recommended)

### WATERMARK_IMAGE_BASE64
- **Default**: none
- **Description**: The image itself as base64 text, used instead of `WATERMARK_IMAGE_PATH`. Use it on hosts where you can't add a file. Create it with `base64 -w0 logo.png` (Linux) or `base64 -i logo.png` (macOS).

### WATERMARK_OPACITY
- **Range**: 0-255
- **Default**: 128
- **Description**: Controls watermark transparency
  - 0 = Completely transparent (invisible)
  - 128 = Semi-transparent (recommended)
  - 255 = Completely opaque

### WATERMARK_SPACING
- **Range**: 10-200 pixels
- **Default**: 50
- **Description**: Space between repeated watermarks
  - Smaller values = More dense watermarking (complete coverage)
  - Larger values = More spaced out watermarks
  - **Recommended**: 10-25 for optimal coverage without overwhelming the image
  - **Note**: The algorithm ensures complete coverage regardless of spacing

### WATERMARK_MAX_SIZE_RATIO
- **Range**: 0.05-0.30 (5%-30%)
- **Default**: 0.15 (15%)
- **Description**: Maximum size of watermark relative to the image being watermarked
  - 0.05 = Very small watermarks (5% of image size) - maximum coverage
  - 0.08 = Small watermarks (8% of image size) - excellent coverage  
  - 0.15 = Medium watermarks (15% of image size) - good balance
  - 0.20+ = Larger watermarks (20%+ of image size) - less coverage
  - **Recommended**: 0.05-0.10 for truly comprehensive coverage

### WATERMARK_TEXT
- **Default**: "WATERMARK"
- **Description**: Fallback text used if image watermark fails to load

## Optimal Settings for Complete Coverage

For maximum coverage with smaller watermarks that truly cover the whole image:

```env
WATERMARK_SPACING=15                # Tight spacing
WATERMARK_MAX_SIZE_RATIO=0.08      # Small watermarks (8% of image size)
WATERMARK_OPACITY=120              # Semi-transparent but visible
```

### Coverage Levels:
- **Maximum Coverage**: `WATERMARK_MAX_SIZE_RATIO=0.05`, `WATERMARK_SPACING=10`
- **Excellent Coverage**: `WATERMARK_MAX_SIZE_RATIO=0.08`, `WATERMARK_SPACING=15`
- **Good Coverage**: `WATERMARK_MAX_SIZE_RATIO=0.12`, `WATERMARK_SPACING=25`
- **Moderate Coverage**: `WATERMARK_MAX_SIZE_RATIO=0.20`, `WATERMARK_SPACING=40`

## How Image Watermarking Works

1. **Complete Coverage**: Your watermark image is repeated across the **entire width and height** of the image
2. **Edge-to-Edge Tiling**: The algorithm ensures watermarks cover every pixel, including edges and corners
3. **Brick Pattern**: Uses an offset pattern for better visual distribution
4. **Opacity Control**: The opacity setting makes watermarks semi-transparent so the original image remains visible
5. **Automatic Scaling**: The system automatically handles different image sizes
6. **Fallback**: If the image watermark fails, it falls back to text-based watermarking

### Coverage Algorithm
- Starts tiling from **negative coordinates** to ensure edge coverage
- Continues tiling **beyond image boundaries** for complete coverage
- Uses alternating row offsets (brick pattern) for optimal distribution
- PIL automatically clips watermarks to image boundaries

## Example Watermark Designs

### Simple Text Logo
```
┌─────────────────┐
│  YOUR NAME      │  ← White text on transparent background
│     HERE        │
└─────────────────┘
```

### Logo with Background
```
┌─────────────────┐
│ ████████████    │  ← Semi-transparent dark background
│ █ YOUR NAME █   │  ← White text/logo
│ █   HERE    █   │
│ ████████████    │
└─────────────────┘
```

## Tips for Best Results

1. **Use Transparency**: PNG files with transparent backgrounds work best
2. **Keep It Small**: Watermarks should be small enough to not overwhelm the image
3. **High Contrast**: Use colors that contrast well with typical image content
4. **Test Different Sizes**: Try different spacing values to find what works best
5. **Semi-Transparent**: Use opacity around 100-150 for good visibility without being too intrusive

## Troubleshooting

### Watermark Not Appearing
- Check that the image file exists at the specified path
- Verify the image format is supported
- Check the console logs for error messages

### Watermark Too Light/Dark
- Adjust the `WATERMARK_OPACITY` setting
- Modify your watermark image's transparency
- Consider changing the watermark colors

### Watermarks Too Dense/Sparse
- Adjust the `WATERMARK_SPACING` setting
- Try values between 20-100 for different densities

### File Not Found Errors
- Ensure the path in `WATERMARK_IMAGE_PATH` is correct
- Check that the `assets/` folder exists
- Verify file permissions allow reading

## Creating Custom Watermarks

You can create watermarks using any image editing software:

### Using GIMP (Free)
1. Create new image (200x50 pixels)
2. Add transparent background
3. Add your text/logo
4. Set layer opacity to 80%
5. Export as PNG

### Using Photoshop
1. Create new document (200x50 pixels, transparent background)
2. Add your text/logo
3. Adjust layer opacity
4. Save as PNG with transparency

### Using Online Tools
- Canva
- GIMP Online
- Photopea (free Photoshop alternative)

## Testing Your Watermark

After setting up your watermark:
1. Start the bot: `python main.py`
2. Post a test image in your Discord channel
3. Check that the watermarked image appears with your custom watermark
4. Adjust settings as needed and restart the bot
