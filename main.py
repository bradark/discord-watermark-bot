#!/usr/bin/env python3
"""
discord-watermark-bot - Discord Image Watermarking Bot
"""

import asyncio
import os
import logging
from dotenv import load_dotenv

from src.bot.discord_bot import create_bot
from src.utils import setup_logging, get_env_var


async def main():
    """Main function to start the Discord Watermark Bot"""
    # Load environment variables
    # Try multiple locations for flexibility
    if os.path.exists('.env'):
        load_dotenv('.env')  # Docker environment
    elif os.path.exists('config/.env'):
        load_dotenv('config/.env')  # Local development
    else:
        # For Docker, environment variables should be passed directly
        pass
    
    # Set up logging
    log_level = get_env_var('LOG_LEVEL', 'INFO')
    setup_logging(log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Discord Watermark Bot...")
    
    # Get configuration from environment
    discord_token = get_env_var('DISCORD_TOKEN')
    channel_id_str = get_env_var('DISCORD_CHANNEL_ID')
    watermark_text = get_env_var('WATERMARK_TEXT', 'WATERMARK BOT')
    watermark_image_path = get_env_var('WATERMARK_IMAGE_PATH')
    watermark_opacity = int(get_env_var('WATERMARK_OPACITY', '128'))
    watermark_spacing = int(get_env_var('WATERMARK_SPACING', '50'))
    max_watermark_size_ratio = float(get_env_var('WATERMARK_MAX_SIZE_RATIO', '0.15'))
    max_file_size_mb = float(get_env_var('MAX_FILE_SIZE_MB', '3.0'))
    original_image_channel_id_str = get_env_var('ORIGINAL_IMAGE_CHANNEL_ID')
    
    # Validate required configuration
    if not discord_token:
        logger.error("DISCORD_TOKEN not found in environment variables!")
        logger.error("Please set DISCORD_TOKEN in your config/.env file")
        return
    
    if not channel_id_str:
        logger.error("DISCORD_CHANNEL_ID not found in environment variables!")
        logger.error("Please set DISCORD_CHANNEL_ID in your config/.env file")
        return
    
    try:
        channel_id = int(channel_id_str)
    except ValueError:
        logger.error(f"Invalid DISCORD_CHANNEL_ID: {channel_id_str}")
        logger.error("DISCORD_CHANNEL_ID must be a valid integer")
        return

    original_image_channel_id = None
    if original_image_channel_id_str:
        try:
            original_image_channel_id = int(original_image_channel_id_str)
        except ValueError:
            logger.warning(
                f"Invalid ORIGINAL_IMAGE_CHANNEL_ID: {original_image_channel_id_str}. "
                "Original images will not be reposted."
            )
    
    # Create and start the bot
    try:
        logger.info(f"Creating bot for channel ID: {channel_id}")
        logger.info(f"Watermark image: {watermark_image_path if watermark_image_path else 'None (using text)'}")
        logger.info(f"Watermark text: {watermark_text}")
        logger.info(f"Watermark opacity: {watermark_opacity}")
        logger.info(f"Watermark spacing: {watermark_spacing}")
        logger.info(f"Max watermark size ratio: {max_watermark_size_ratio}")
        logger.info(f"Max file size: {max_file_size_mb}MB")
        logger.info(
            f"Original images channel: {original_image_channel_id if original_image_channel_id else 'not configured (original repost disabled)'}"
        )
        
        bot = await create_bot(
            discord_token, 
            channel_id, 
            watermark_image_path,
            watermark_text,
            watermark_opacity,
            watermark_spacing,
            max_watermark_size_ratio,
            max_file_size_mb,
            original_image_channel_id
        )
        
        logger.info("Starting Discord bot...")
        await bot.start(discord_token)
        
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
