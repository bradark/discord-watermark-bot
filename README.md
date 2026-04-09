# discord-watermark-bot

A Discord bot that automatically watermarks images posted in a specific channel. When an image is posted, the bot will:
1. Instantly delete the original image
2. Post the original image (without watermark) to a configured channel
3. Add a watermark to the image
4. Post the watermarked image back to the channel

## Features

- 🖼️ **Automatic Image Processing**: Detects and processes all image attachments
- 🗑️ **Instant Deletion**: Removes original images immediately
- 🏷️ **Custom Image Watermarking**: Uses your custom watermark image that tiles across the entire image
- 📝 **Text Watermark Fallback**: Falls back to text watermarks if image watermark fails
- 🎯 **Channel-Specific**: Monitors only the specified channel
- ⚙️ **Configurable**: Adjustable opacity, spacing, and watermark settings
- 🛡️ **Error Handling**: Robust error handling and logging
- 📊 **Status Commands**: Built-in status and ping commands

## Setup

### 1. Discord Bot Creation
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to the "Bot" section and create a bot
4. Copy the bot token
5. Enable the following permissions:
   - Send Messages
   - Manage Messages (to delete original images)
   - Attach Files
   - Use Slash Commands

### 2. Installation

1. Clone the repository:
```bash
git clone https://github.com/bradark/discord-watermark-bot.git
cd discord-watermark-bot
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
- Windows: `venv\Scripts\activate`
- macOS/Linux: `source venv/bin/activate`

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Run the setup script:
```bash
python setup.py
```

6. Edit `config/.env` with your Discord bot token and channel ID:
```env
DISCORD_TOKEN=your_bot_token_here
DISCORD_CHANNEL_ID=your_channel_id_here
ORIGINAL_IMAGE_CHANNEL_ID=your_original_images_channel_id_here
WATERMARK_IMAGE_PATH=assets/watermark.png
WATERMARK_OPACITY=128
WATERMARK_SPACING=50
WATERMARK_TEXT=WATERMARK BOT
```

### 4. Customize Your Watermark (Optional)
Replace `assets/watermark.png` with your own watermark image. See [Watermark Guide](docs/watermark-guide.md) for detailed instructions.

### 3. Getting Channel ID
1. Enable Developer Mode in Discord (User Settings > Advanced > Developer Mode)
2. Right-click on your target channel
3. Select "Copy ID"

## Usage

### Starting the Bot
```bash
python main.py
```

### Bot Commands
- `!status` - Check bot status and configuration
- `!ping` - Test bot responsiveness

### How It Works
1. User posts an image in the monitored channel
2. Bot immediately deletes the original message
3. Bot reposts the original image (without watermark) to the configured original-images channel
4. Bot downloads and processes the image
5. Bot adds a repeating watermark pattern across the entire image
6. Bot posts the watermarked image back to the monitored channel

### Watermark Types
- **Image Watermarks**: Custom PNG/JPEG images that tile across the image
- **Text Watermarks**: Text-based fallback watermarks
- **Configurable**: Adjustable opacity, spacing, and positioning

### Supported Image Formats
- PNG
- JPEG/JPG
- GIF
- BMP
- WebP

## Project Structure

```
discord-watermark-bot/
├── main.py                     # Main application entry point
├── setup.py                    # Setup script for configuration
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── config/                     # Configuration files
│   ├── .env.example           # Environment variables template
│   └── .env                   # Your actual configuration (created by setup)
├── src/                       # Source code modules
│   ├── __init__.py
│   ├── bot/                   # Bot-related modules
│   │   ├── __init__.py
│   │   └── discord_bot.py     # Discord bot implementation
│   └── utils/                 # Utility functions
│       ├── __init__.py
│       ├── image_processor.py # Image watermarking functionality
│       └── config.py          # Configuration management
└── tests/                     # Test files
    ├── __init__.py
    ├── test_main.py
    └── test_image_processor.py
```

## Configuration

### Environment Variables
- `DISCORD_TOKEN` - Your Discord bot token (required)
- `DISCORD_CHANNEL_ID` - Target channel ID to monitor (required)
- `ORIGINAL_IMAGE_CHANNEL_ID` - Channel ID to post original images before watermarking (optional, if omitted originals are not reposted)
- `WATERMARK_TEXT` - Text to add to images (default: "WATERMARK BOT")
- `LOG_LEVEL` - Logging level (default: "INFO")
- `DEBUG` - Enable debug mode (default: "False")

### Watermark Customization
The watermark is added to the bottom-right corner of images with:
- Semi-transparent background
- White text
- Font size scales with image size
- Configurable opacity

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
