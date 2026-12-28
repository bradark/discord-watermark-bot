"""
Configuration management for Watermark Bot

Every setting comes from an environment variable. They are described in .env.example.
"""

import logging
import os
import re
from pathlib import Path
from typing import Callable, Optional

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_env_file() -> None:
    """Load .env (or config/.env) if there is one. Variables that are already set win."""
    for env_file in (PROJECT_ROOT / '.env', PROJECT_ROOT / 'config' / '.env'):
        if env_file.exists():
            load_dotenv(env_file)
            return


def fill_template(template: str, **values) -> str:
    """Replace {name} placeholders in one pass, so placeholders typed by users are left alone"""
    return re.sub(r'\{(\w+)\}', lambda m: str(values.get(m[1], m[0])), template)


class Config:
    """Bot settings, read from environment variables"""

    def __init__(self):
        self.errors: list[str] = []

        # Discord
        self.discord_token = os.getenv('DISCORD_TOKEN')
        self.discord_channel_id = self._number('DISCORD_CHANNEL_ID', None, int)
        self.original_image_channel_id = self._optional_channel_id('ORIGINAL_IMAGE_CHANNEL_ID')
        self.delete_original_message = self._bool('DELETE_ORIGINAL_MESSAGE', True)

        # Watermark
        self.watermark_image_path = self._path('WATERMARK_IMAGE_PATH')
        self.watermark_text = os.getenv('WATERMARK_TEXT', 'WATERMARK BOT')
        self.watermark_font_path = os.getenv('WATERMARK_FONT_PATH') or 'arial.ttf'
        self.watermark_opacity = self._number('WATERMARK_OPACITY', 128, int)
        self.watermark_spacing = self._number('WATERMARK_SPACING', 50, int)
        self.max_watermark_size_ratio = self._number('WATERMARK_MAX_SIZE_RATIO', 0.15, float)
        self.watermarked_filename_suffix = os.getenv('WATERMARKED_FILENAME_SUFFIX', '_watermarked')

        # Posts
        self.webhook_username = os.getenv('WEBHOOK_USERNAME') or 'Watermark Bot'
        self.webhook_avatar_url = os.getenv(
            'WEBHOOK_AVATAR_URL', 'https://example.com/logo.jpg'
        )
        self.webhook_name = os.getenv('WEBHOOK_NAME') or 'Watermark Bot Webhook'

        # Messages
        self.success_message = self._text('SUCCESS_MESSAGE', 'Success from {author}!')
        self.success_message_with_text = self._text(
            'SUCCESS_MESSAGE_WITH_TEXT', '{content} - Success from {author}!'
        )
        self.original_image_message = self._text(
            'ORIGINAL_IMAGE_MESSAGE',
            'Original upload submitted by {display_name} ({username}) ({user_id})!'
        )
        self.processing_dm = self._text('PROCESSING_DM', 'Processing your success post...')
        self.completion_dm = self._text('COMPLETION_DM', 'Your success has been posted! {link}')

        # Limits
        self.aws_deployment = self._bool('AWS_DEPLOYMENT', False)
        self.max_file_size_mb = self._number('MAX_FILE_SIZE_MB', 3.0, float)
        self.max_processing_size_mb = self._number('MAX_PROCESSING_SIZE_MB', 50.0, float)
        self.processing_timeout_seconds = self._number(
            'PROCESSING_TIMEOUT_SECONDS', 120 if self.aws_deployment else 180, float
        )

    def _number(self, key: str, default, convert: Callable):
        """Get a numeric setting, recording an error if it isn't a number"""
        value = os.getenv(key)
        if not value:
            return default
        try:
            return convert(value)
        except ValueError:
            self.errors.append(f"{key} must be a number, got '{value}'")
            return default

    def _optional_channel_id(self, key: str) -> Optional[int]:
        """Get a channel ID that the bot can run without"""
        value = os.getenv(key)
        if not value:
            return None
        try:
            return int(value)
        except ValueError:
            logging.getLogger(__name__).warning(
                f"Invalid {key}: {value}. Original images will not be reposted."
            )
            return None

    def _bool(self, key: str, default: bool) -> bool:
        value = os.getenv(key)
        return value.strip().lower() in ('true', '1', 'yes', 'on') if value else default

    def _path(self, key: str) -> Optional[str]:
        """Get a file path. Relative paths start from the project folder."""
        value = os.getenv(key)
        return str(PROJECT_ROOT / Path(value).expanduser()) if value else None

    def _text(self, key: str, default: str) -> str:
        return os.getenv(key, default).replace('\\n', '\n')

    def validate(self) -> list[str]:
        """Return a list of problems that stop the bot from starting"""
        errors = list(self.errors)
        if not self.discord_token:
            errors.append("DISCORD_TOKEN is required")
        if not os.getenv('DISCORD_CHANNEL_ID'):
            errors.append("DISCORD_CHANNEL_ID is required")
        return errors
