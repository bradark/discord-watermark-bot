"""
Configuration management for Watermark Bot
"""

import os
from typing import Optional
from dotenv import load_dotenv


class Config:
    """Configuration class for the bot"""
    
    def __init__(self, env_file: str = 'config/.env'):
        """Load configuration from environment file"""
        load_dotenv(env_file)
        
        # Discord configuration
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.discord_channel_id = self._get_int_env('DISCORD_CHANNEL_ID')
        self.original_image_channel_id = self._get_int_env('ORIGINAL_IMAGE_CHANNEL_ID')
        self.watermark_text = os.getenv('WATERMARK_TEXT', 'WATERMARK BOT')
        self.watermark_image_path = os.getenv('WATERMARK_IMAGE_PATH')
        self.watermark_opacity = self._get_int_env('WATERMARK_OPACITY', 128)
        self.watermark_spacing = self._get_int_env('WATERMARK_SPACING', 50)
        
        # Logging configuration
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.debug = os.getenv('DEBUG', 'False').lower() == 'true'
        
        # Bot configuration
        self.bot_name = os.getenv('BOT_NAME', 'Watermark Bot')
        self.bot_version = os.getenv('BOT_VERSION', '1.0.0')
    
    def _get_int_env(self, key: str, default: Optional[int] = None) -> Optional[int]:
        """Get an integer environment variable"""
        value = os.getenv(key)
        if value is None:
            return default
        try:
            return int(value)
        except ValueError:
            return default
    
    def validate(self) -> list[str]:
        """Validate configuration and return list of errors"""
        errors = []
        
        if not self.discord_token:
            errors.append("DISCORD_TOKEN is required")
        
        if self.discord_channel_id is None:
            errors.append("DISCORD_CHANNEL_ID is required and must be a valid integer")
        
        return errors
    
    def __str__(self) -> str:
        """String representation of config (hiding sensitive data)"""
        return f"Config(bot_name={self.bot_name}, channel_id={self.discord_channel_id}, watermark='{self.watermark_text}')"
