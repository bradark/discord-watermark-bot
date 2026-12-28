#!/usr/bin/env python3
"""
discord-watermark-bot - Discord Image Watermarking Bot
"""

import asyncio
import logging

from src.bot.discord_bot import WatermarkBot
from src.utils import setup_logging, get_env_var
from src.utils.config import Config, load_env_file


async def main():
    """Main function to start the Discord Watermark Bot"""
    load_env_file()
    
    # Set up logging
    setup_logging(get_env_var('LOG_LEVEL', 'INFO'))
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Discord Watermark Bot...")
    
    config = Config()
    errors = config.validate()
    if errors:
        for error in errors:
            logger.error(f"Configuration error: {error}")
        logger.error("Set these as environment variables or in your .env file (see .env.example)")
        return
    
    # Create and start the bot
    try:
        logger.info(f"Creating bot for channel ID: {config.discord_channel_id}")
        logger.info(f"Watermark image: {config.watermark_image_path or 'None (using text)'}")
        logger.info(f"Watermark text: {config.watermark_text}")
        logger.info(f"Watermark opacity: {config.watermark_opacity}")
        logger.info(f"Watermark spacing: {config.watermark_spacing}")
        logger.info(f"Max watermark size ratio: {config.max_watermark_size_ratio}")
        logger.info(f"Max file size: {config.max_file_size_mb}MB")
        logger.info(
            f"Original images channel: {config.original_image_channel_id or 'not configured (original repost disabled)'}"
        )
        
        bot = WatermarkBot(config)
        
        logger.info("Starting Discord bot...")
        await bot.start(config.discord_token)
        
    except Exception as e:
        logger.error(f"Failed to start bot: {str(e)}")
        raise


def run_bot():
    """Run the bot with proper async handling"""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user")
    except Exception as e:
        print(f"Bot crashed: {str(e)}")


if __name__ == "__main__":
    run_bot()
