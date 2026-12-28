"""
Discord bot that watermarks images posted in a channel
"""

import asyncio
import io
import logging
import os

import aiohttp
import discord

from ..utils.config import Config, fill_template
from ..utils.image_processor import ImageProcessor

IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp')
MAX_FILES_PER_MESSAGE = 10  # Discord's limit


class WatermarkBot(discord.Client):
    """Discord bot for processing images with watermarks"""

    def __init__(self, config: Config):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)

        self.config = config
        self.image_processor = ImageProcessor(
            config.watermark_image_path,
            config.watermark_text,
            font_path=config.watermark_font_path,
            watermark_image_base64=config.watermark_image_base64
        )
        self.logger = logging.getLogger(__name__)

    async def on_ready(self):
        """Called when the bot is ready"""
        self.logger.info(f'{self.user} has connected to Discord!')
        self._log_channel('target channel', self.config.discord_channel_id)
        if self.config.original_image_channel_id:
            self._log_channel('original image channel', self.config.original_image_channel_id)
        else:
            self.logger.warning('Original images channel ID not set; original images will not be reposted')

    def _log_channel(self, description: str, channel_id: int):
        channel = self.get_channel(channel_id)
        if channel:
            self.logger.info(f'Found {description}: {channel.name} ({channel_id})')
        else:
            self.logger.warning(f'Could not find {description} with ID: {channel_id}')

    async def on_message(self, message):
        """Handle incoming messages"""
        # Skip webhooks (including our own) and bots (including ourselves)
        if message.webhook_id is not None or message.author.bot:
            return

        if message.channel.id != self.config.discord_channel_id:
            return

        attachments = [att for att in message.attachments if att.filename.lower().endswith(IMAGE_EXTENSIONS)]
        if not attachments:
            return

        self.logger.info(f'Processing message from {message.author} with {len(attachments)} image(s)')

        # Download all images BEFORE deleting the message (URLs become invalid after deletion)
        images = await self.download_images(attachments)

        if self.config.delete_original_message:
            try:
                await message.delete()
                self.logger.info(f'Deleted original message with {len(attachments)} image(s)')
            except discord.errors.NotFound:
                self.logger.warning('Original message was already deleted')
                return
            except discord.errors.Forbidden:
                self.logger.error('No permission to delete the original message')
                return

        if images:
            await self.process_images(message, images)
        else:
            self.logger.warning('No images were successfully downloaded')

    async def download_images(self, attachments):
        """Download attachments, returning (image bytes, filename) for each one that worked"""
        images = []
        async with aiohttp.ClientSession() as session:
            for attachment in attachments:
                try:
                    async with session.get(attachment.url) as response:
                        if response.status == 200:
                            images.append((await response.read(), attachment.filename))
                            self.logger.info(f'Successfully downloaded: {attachment.filename}')
                        else:
                            self.logger.error(f'Failed to download {attachment.filename}: HTTP {response.status}')
                except Exception as e:
                    self.logger.error(f'Error downloading image {attachment.filename}: {str(e)}')
        return images

    async def process_images(self, message, images):
        """Repost the originals, then watermark the images and post the results"""
        await self.send_dm(message.author, self.config.processing_dm)
        await self.send_original_images(message, images)

        watermarked = []
        for image_bytes, filename in images:
            result = await self.watermark_image(image_bytes, filename)
            if result is not None:
                name, ext = os.path.splitext(filename)
                watermarked.append((result, f"{name}{self.config.watermarked_filename_suffix}{ext}"))

        if not watermarked:
            self.logger.warning('No images were successfully processed')
            return

        posted_message = await self.send_watermarked_images(message, watermarked)
        if posted_message:
            link = f"https://discord.com/channels/{posted_message.guild.id}/{posted_message.channel.id}/{posted_message.id}"
            await self.send_dm(message.author, fill_template(self.config.completion_dm, link=link))

    async def watermark_image(self, image_bytes, filename):
        """Watermark one image, returning its bytes or None if it can't be processed"""
        if not self.image_processor.is_valid_image(image_bytes):
            self.logger.warning(f'Invalid image file: {filename}')
            return None

        size_mb = len(image_bytes) / (1024 * 1024)
        max_size_mb = self.config.max_processing_size_mb  # Prevents crashes
        if size_mb > max_size_mb:
            self.logger.error(f'Image too large: {size_mb:.2f}MB (limit: {max_size_mb:g}MB)')
            return None

        timeout = self.config.processing_timeout_seconds
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(
                    self.image_processor.add_watermark,
                    image_bytes,
                    opacity=self.config.watermark_opacity,
                    spacing=self.config.watermark_spacing,
                    max_watermark_size_ratio=self.config.max_watermark_size_ratio,
                    max_file_size_mb=self.config.max_file_size_mb
                ),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            self.logger.error(f'Processing timeout for {filename} (>{timeout:g} seconds) - skipping')
            return None
        except Exception as e:
            self.logger.error(f'Failed to process image {filename}: {str(e)}')
            return None

        watermarked = result.getvalue()
        self.logger.info(f'Successfully processed {filename}: {len(watermarked) / (1024 * 1024):.2f}MB')
        return watermarked

    async def send_original_images(self, message, images):
        """Send original images to the configured channel, if there is one"""
        channel_id = self.config.original_image_channel_id
        if not channel_id:
            return
        channel = self.get_channel(channel_id)
        if channel is None:
            self.logger.error(f'Original image channel {channel_id} not found')
            return

        content = fill_template(
            self.config.original_image_message,
            display_name=message.author.display_name,
            username=message.author,
            user_id=message.author.id
        )
        if message.content:
            content = f"{message.content}\n{content}"

        try:
            await self.post_images(channel, content, images)
        except Exception as e:
            self.logger.error(f'Error sending original images: {str(e)}')

    async def send_watermarked_images(self, message, images):
        """Send watermarked images to the channel they came from, returning the posted message"""
        template = self.config.success_message_with_text if message.content else self.config.success_message
        content = fill_template(template, author=message.author.mention, content=message.content)
        try:
            return await self.post_images(message.channel, content, images)
        except Exception as e:
            self.logger.error(f'Error sending processed images: {str(e)}')
            try:
                await message.channel.send(content=f"Error processing images from {message.author.mention}: {str(e)}")
            except Exception as send_error:
                self.logger.error(f'Could not post the error message: {str(send_error)}')
            return None

    async def post_images(self, channel, content, images):
        """Post images through a webhook, or as the bot if that fails. Returns the first message."""
        webhook = await self.get_or_create_webhook(channel)
        if webhook:
            appearance = {'wait': True}
            if self.config.webhook_username:
                appearance['username'] = self.config.webhook_username
            if self.config.webhook_avatar_url:
                appearance['avatar_url'] = self.config.webhook_avatar_url
            try:
                return await self.send_in_batches(webhook.send, content, images, **appearance)
            except Exception as e:
                self.logger.warning(f'Webhook failed, falling back to bot message: {e}')

        return await self.send_in_batches(channel.send, content, images)

    async def send_in_batches(self, send, content, images, **options):
        """Send images in as many messages as needed, with the text on the first one"""
        first_message = None
        for i in range(0, len(images), MAX_FILES_PER_MESSAGE):
            batch = images[i:i + MAX_FILES_PER_MESSAGE]
            files = [discord.File(io.BytesIO(image_bytes), filename=filename) for image_bytes, filename in batch]
            if i == 0:
                first_message = await send(content=content, files=files, **options)
            else:
                await send(files=files, **options)
        self.logger.info(f'Sent {len(images)} image(s)')
        return first_message

    async def send_dm(self, user, text):
        """Send a DM to the user. Does nothing if the text is empty."""
        if not text:
            return
        try:
            await user.send(text)
            self.logger.info(f'Sent DM to {user.name}')
        except discord.errors.Forbidden:
            self.logger.warning(f'Cannot send DM to {user.name} - DMs may be disabled')
        except Exception as e:
            self.logger.error(f'Error sending DM to {user.name}: {str(e)}')

    async def get_or_create_webhook(self, channel):
        """Get the bot's webhook for the channel, creating it if needed"""
        try:
            for webhook in await channel.webhooks():
                if webhook.name == self.config.webhook_name:
                    return webhook

            webhook = await channel.create_webhook(
                name=self.config.webhook_name,
                reason="For posting watermarked images"
            )
            self.logger.info(f'Created new webhook for channel {channel.name}')
            return webhook
        except discord.errors.Forbidden:
            self.logger.warning(f'No permission to create webhook in {channel.name}')
            return None
        except Exception as e:
            self.logger.error(f'Error managing webhook for {channel.name}: {str(e)}')
            return None
