"""
Discord bot implementation for Watermark Bot
"""

import discord
from discord.ext import commands
import asyncio
import aiohttp
import os
import io
import logging
from typing import Optional

from ..utils.image_processor import ImageProcessor


class WatermarkBot(commands.Bot):
    """Discord bot for processing images with watermarks"""
    
    def __init__(self, channel_id: int, watermark_image_path: str = None, watermark_text: str = "WATERMARK BOT", watermark_opacity: int = 128, watermark_spacing: int = 50, max_watermark_size_ratio: float = 0.15, max_file_size_mb: float = 8.0, original_image_channel_id: Optional[int] = None):
        # Set up intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        
        super().__init__(command_prefix='!', intents=intents)
        
        self.target_channel_id = channel_id
        self.original_image_channel_id = original_image_channel_id
        self.watermark_opacity = watermark_opacity
        self.watermark_spacing = watermark_spacing
        self.max_watermark_size_ratio = max_watermark_size_ratio
        self.max_file_size_mb = max_file_size_mb
        self.image_processor = ImageProcessor(watermark_image_path, watermark_text)
        self.logger = logging.getLogger(__name__)
        
    async def on_ready(self):
        """Called when the bot is ready"""
        self.logger.info(f'{self.user} has connected to Discord!')
        self.logger.info(f'Monitoring channel ID: {self.target_channel_id}')
        if self.original_image_channel_id:
            self.logger.info(f'Original images channel ID: {self.original_image_channel_id}')
        else:
            self.logger.warning('Original images channel ID not set; original images will not be reposted')
        
        # Verify the target channel exists
        channel = self.get_channel(self.target_channel_id)
        if channel:
            self.logger.info(f'Found target channel: {channel.name}')
        else:
            self.logger.warning(f'Could not find channel with ID: {self.target_channel_id}')

        # Verify original image channel if configured
        if self.original_image_channel_id:
            original_channel = self.get_channel(self.original_image_channel_id)
            if original_channel:
                self.logger.info(f'Found original image channel: {original_channel.name}')
            else:
                self.logger.warning(f'Could not find original image channel with ID: {self.original_image_channel_id}')
    
    async def on_message(self, message):
        """Handle incoming messages"""
        # Don't respond to our own messages
        if message.author == self.user:
            return
        
        # Don't respond to webhook messages (including our own webhook)
        if message.webhook_id is not None:
            return
        
        # Don't respond to other bots
        if message.author.bot:
            return
        
        # Only process messages from the target channel
        if message.channel.id != self.target_channel_id:
            return
        
        # Check if the message has attachments
        if not message.attachments:
            return
        
        # Find all image attachments
        image_attachments = [att for att in message.attachments if self.is_image_attachment(att)]
        
        if not image_attachments:
            return
            
        self.logger.info(f'Processing message from {message.author} with {len(image_attachments)} image(s)')
        
        # Download all images BEFORE deleting the message (URLs become invalid after deletion)
        downloaded_images = []
        for attachment in image_attachments:
            try:
                self.logger.info(f'Downloading image: {attachment.filename}')
                
                # Download the image while the message still exists
                async with aiohttp.ClientSession() as session:
                    async with session.get(attachment.url) as response:
                        if response.status == 200:
                            image_bytes = await response.read()
                            downloaded_images.append((image_bytes, attachment.filename))
                            self.logger.info(f'Successfully downloaded: {attachment.filename}')
                        else:
                            self.logger.error(f'Failed to download image: HTTP {response.status}')
            except Exception as e:
                self.logger.error(f'Error downloading image {attachment.filename}: {str(e)}')
        
        # Now delete the original message immediately after downloading
        try:
            await message.delete()
            self.logger.info(f'Immediately deleted original message with {len(image_attachments)} image(s)')
        except discord.errors.NotFound:
            self.logger.warning('Original message was already deleted')
            return
        except discord.errors.Forbidden:
            self.logger.error('No permission to delete the original message')
            return
        
        # Process the downloaded images
        if downloaded_images:
            await self.process_downloaded_images(message, downloaded_images)
        else:
            self.logger.warning('No images were successfully downloaded')
    
    def is_image_attachment(self, attachment) -> bool:
        """Check if attachment is an image"""
        image_extensions = ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp']
        return any(attachment.filename.lower().endswith(ext) for ext in image_extensions)
    
    async def process_downloaded_images(self, message, downloaded_images):
        """Process pre-downloaded images (after message deletion)"""
        # Send initial DM to user
        await self.send_processing_dm(message.author)

        # Send original images before watermarking
        originals_sent = await self.send_original_images(message, downloaded_images)
        if not originals_sent:
            self.logger.warning('Failed to send original images to configured channel')
        
        processed_images = []
        failed_images = []
        
        # Process all downloaded images
        for image_bytes, filename in downloaded_images:
            try:
                self.logger.info(f'Processing downloaded image: {filename}')
                
                # Validate it's a real image
                if not self.image_processor.is_valid_image(image_bytes):
                    self.logger.warning(f'Invalid image file: {filename}')
                    failed_images.append(filename)
                    continue
                
                # Check file size before processing
                file_size_mb = len(image_bytes) / (1024 * 1024)
                if file_size_mb > 50:  # 50MB limit to prevent crashes
                    self.logger.error(f'Image too large: {file_size_mb:.2f}MB (limit: 50MB)')
                    failed_images.append(f"{filename} (too large: {file_size_mb:.1f}MB)")
                    continue
                
                # Add watermark with compression (with error handling)
                try:
                    self.logger.info(f'Starting watermark processing for: {filename}')
                    
                    # AWS-specific timeout adjustments
                    aws_deployment = os.getenv('AWS_DEPLOYMENT', 'false').lower() == 'true'
                    timeout_seconds = 120 if aws_deployment else 180  # Shorter timeout on AWS
                    
                    # Process with timeout to prevent hanging/crashes
                    watermarked_image = await asyncio.wait_for(
                        asyncio.to_thread(
                            self.image_processor.add_watermark,
                            image_bytes,
                            opacity=self.watermark_opacity,
                            spacing=self.watermark_spacing,
                            max_watermark_size_ratio=self.max_watermark_size_ratio,
                            max_file_size_mb=self.max_file_size_mb
                        ),
                        timeout=timeout_seconds  # AWS: 2 minutes, Local: 3 minutes
                    )
                    
                    # Log the compressed file size
                    compressed_size_mb = watermarked_image.tell() / (1024 * 1024)
                    self.logger.info(f'Successfully processed {filename}: {compressed_size_mb:.2f}MB')
                    
                except asyncio.TimeoutError:
                    timeout_min = 2 if aws_deployment else 3
                    self.logger.error(f'Processing timeout for {filename} (>{timeout_min} minutes) - skipping')
                    failed_images.append(f"{filename} (timeout)")
                    continue
                    
                except Exception as e:
                    self.logger.error(f'Failed to process image {filename}: {str(e)}')
                    failed_images.append(f"{filename} (processing failed)")
                    continue
                
                # Create a new filename for the watermarked image
                name, ext = os.path.splitext(filename)
                watermarked_filename = f"{name}_watermarked{ext}"
                
                # Store the processed image
                processed_images.append((watermarked_image, watermarked_filename))
                self.logger.info(f'Successfully processed: {watermarked_filename}')
                
            except Exception as e:
                self.logger.error(f'Error processing image {filename}: {str(e)}')
                failed_images.append(filename)
        
        # Send all processed images if any were successfully processed
        if processed_images:
            # Send all processed images and get the message with the results
            posted_message = await self.send_processed_images(message, processed_images, failed_images)
            
            # Send completion DM to user with link
            if posted_message:
                await self.send_completion_dm(message.author, posted_message)
        else:
            self.logger.warning('No images were successfully processed')

    def get_original_image_channel(self):
        """Get destination channel for original (non-watermarked) images"""
        if not self.original_image_channel_id:
            self.logger.error('ORIGINAL_IMAGE_CHANNEL_ID is not configured; cannot send original images')
            return None

        channel = self.get_channel(self.original_image_channel_id)
        if channel is None:
            self.logger.error(f'Original image channel {self.original_image_channel_id} not found')
            return None
        return channel

    def create_files_from_downloaded_images(self, downloaded_images):
        """Create Discord file objects from downloaded image bytes"""
        files = []
        for image_bytes, filename in downloaded_images:
            image_stream = io.BytesIO(image_bytes)
            image_stream.seek(0)
            files.append(discord.File(image_stream, filename=filename))
        return files

    async def send_original_images(self, message, downloaded_images):
        """Send original images to configured channel before watermarking"""
        if not downloaded_images:
            return False

        destination_channel = self.get_original_image_channel()
        if destination_channel is None:
            return False

        submitter_name = message.author.display_name
        submitter_username = str(message.author)
        submitter_id = message.author.id

        if len(message.content) > 0:
            original_message = (
                f"{message.content}\n"
                f"Original upload submitted by {submitter_name} ({submitter_username}) ({submitter_id})!"
            )
        else:
            original_message = (
                f"Original upload submitted by {submitter_name} ({submitter_username}) ({submitter_id})!"
            )

        try:
            # Try webhook first to preserve custom appearance
            try:
                webhook = await self.get_or_create_webhook(destination_channel)

                if webhook:
                    avatar_url = 'https://example.com/logo.jpg'

                    if len(downloaded_images) <= 10:
                        files = self.create_files_from_downloaded_images(downloaded_images)
                        await webhook.send(
                            content=original_message,
                            files=files,
                            username="Watermark Bot",
                            avatar_url=avatar_url,
                            wait=True
                        )
                    else:
                        for i in range(0, len(downloaded_images), 10):
                            batch = downloaded_images[i:i + 10]
                            files = self.create_files_from_downloaded_images(batch)
                            if i == 0:
                                await webhook.send(
                                    content=original_message,
                                    files=files,
                                    username="Watermark Bot",
                                    avatar_url=avatar_url,
                                    wait=True
                                )
                            else:
                                await webhook.send(
                                    files=files,
                                    username="Watermark Bot",
                                    avatar_url=avatar_url,
                                    wait=True
                                )

                    self.logger.info(
                        f'Sent {len(downloaded_images)} original image(s) to channel {destination_channel.id} via webhook'
                    )
                    return True

            except Exception as webhook_error:
                self.logger.warning(f'Webhook failed for original images, falling back to bot message: {webhook_error}')

            # Fallback to regular bot message
            if len(downloaded_images) <= 10:
                files = self.create_files_from_downloaded_images(downloaded_images)
                await destination_channel.send(content=original_message, files=files)
            else:
                for i in range(0, len(downloaded_images), 10):
                    batch = downloaded_images[i:i + 10]
                    files = self.create_files_from_downloaded_images(batch)
                    if i == 0:
                        await destination_channel.send(content=original_message, files=files)
                    else:
                        await destination_channel.send(files=files)

            self.logger.info(
                f'Sent {len(downloaded_images)} original image(s) to channel {destination_channel.id} with bot fallback'
            )
            return True

        except Exception as e:
            self.logger.error(f'Error sending original images: {str(e)}')
            return False

    async def process_multiple_images(self, message, image_attachments):
        """Process multiple image attachments from a single message"""
        # Send initial DM to user
        await self.send_processing_dm(message.author)
        
        processed_images = []
        failed_images = []
        
        # Process all images
        for attachment in image_attachments:
            try:
                self.logger.info(f'Processing image: {attachment.filename}')
                
                # Download the image
                async with aiohttp.ClientSession() as session:
                    async with session.get(attachment.url) as response:
                        if response.status == 200:
                            image_bytes = await response.read()
                        else:
                            self.logger.error(f'Failed to download image: HTTP {response.status}')
                            failed_images.append(attachment.filename)
                            continue
                
                # Validate it's a real image
                if not self.image_processor.is_valid_image(image_bytes):
                    self.logger.warning(f'Invalid image file: {attachment.filename}')
                    failed_images.append(attachment.filename)
                    continue
                
                # Add watermark with compression
                watermarked_image = self.image_processor.add_watermark(
                    image_bytes, 
                    opacity=self.watermark_opacity,
                    spacing=self.watermark_spacing,
                    max_watermark_size_ratio=self.max_watermark_size_ratio,
                    max_file_size_mb=self.max_file_size_mb
                )
                
                # Log the compressed file size
                file_size_mb = watermarked_image.tell() / (1024 * 1024)
                self.logger.info(f'Compressed image size: {file_size_mb:.2f}MB')
                
                # Create a new filename for the watermarked image
                name, ext = os.path.splitext(attachment.filename)
                watermarked_filename = f"{name}_watermarked{ext}"
                
                # Store the processed image
                processed_images.append((watermarked_image, watermarked_filename))
                self.logger.info(f'Successfully processed: {watermarked_filename}')
                
            except Exception as e:
                self.logger.error(f'Error processing image {attachment.filename}: {str(e)}')
                failed_images.append(attachment.filename)
        
        # Send all processed images if any were successfully processed
        if processed_images:
            # Send all processed images and get the message with the results
            posted_message = await self.send_processed_images(message, processed_images, failed_images)
            
            # Send completion DM to user with link
            if posted_message:
                await self.send_completion_dm(message.author, posted_message)
        else:
            self.logger.warning('No images were successfully processed')
    
    async def send_processed_images(self, message, processed_images, failed_images):
        """Send all processed images back to the channel using webhook to mimic original user"""
        try:
            # Prepare files for sending
            files = []
            for watermarked_image, filename in processed_images:
                watermarked_image.seek(0)  # Reset stream position
                files.append(discord.File(watermarked_image, filename=filename))
            
            success_message = ""

            # Create simple success message
            if len(message.content) > 0:
                success_message = f"{message.content} - Success from {message.author.mention}!"
            else:
                success_message = f"Success from {message.author.mention}!"
            
            # Try to use webhook to send as the original user
            try:
                # Get or create webhook for the channel
                webhook = await self.get_or_create_webhook(message.channel)
                
                if webhook:
                    # Get the user's avatar URL using our dedicated method
                    avatar_url = self.get_user_avatar_url(message.author)
                    avatar_url = 'https://example.com/logo.jpg'
                    self.logger.info(f'Using avatar URL: {avatar_url}')
                    
                    # Send using webhook with original user's name and avatar
                    if len(files) <= 10:
                        posted_message = await webhook.send(
                            content=success_message,
                            files=files,
                            username="Watermark Bot",
                            avatar_url=avatar_url,
                            wait=True
                        )
                        self.logger.info(f'Sent {len(files)} watermarked images via webhook as {message.author.display_name}')
                        return posted_message
                    else:
                        # Handle multiple batches with webhook
                        first_message = None
                        for i in range(0, len(files), 10):
                            batch = files[i:i+10]
                            if i == 0:
                                first_message = await webhook.send(
                                    content=success_message,
                                    files=batch,
                                    username="Watermark Bot",
                                    avatar_url=avatar_url,
                                    wait=True
                                )
                            else:
                                await webhook.send(
                                    files=batch,
                                    username="Watermark Bot",
                                    avatar_url=avatar_url,
                                    wait=True
                                )
                        self.logger.info(f'Sent {len(files)} watermarked images via webhook in batches')
                        return first_message
                        
            except Exception as webhook_error:
                self.logger.warning(f'Webhook failed, falling back to bot message: {webhook_error}')
                
                # Fallback to regular bot message
                if len(files) <= 10:
                    posted_message = await message.channel.send(content=success_message, files=files)
                    self.logger.info(f'Sent {len(files)} watermarked images with bot fallback')
                    return posted_message
                else:
                    first_message = None
                    for i in range(0, len(files), 10):
                        batch = files[i:i+10]
                        if i == 0:
                            first_message = await message.channel.send(content=success_message, files=batch)
                        else:
                            await message.channel.send(files=batch)
                    self.logger.info(f'Sent {len(files)} watermarked images with bot fallback in batches')
                    return first_message
                
        except Exception as e:
            self.logger.error(f'Error sending processed images: {str(e)}')
            
            # Try to send an error message
            try:
                error_message = f"Error processing images from {message.author.mention}: {str(e)}"
                await message.channel.send(content=error_message)
            except:
                pass  # If we can't send error message, just log it
            return None
    
    async def send_processing_dm(self, user):
        """Send a DM to the user indicating processing has started"""
        try:
            await user.send("Processing your success post...")
            self.logger.info(f'Sent processing DM to {user.name}')
        except discord.errors.Forbidden:
            self.logger.warning(f'Cannot send DM to {user.name} - DMs may be disabled')
        except Exception as e:
            self.logger.error(f'Error sending processing DM to {user.name}: {str(e)}')
    
    async def send_completion_dm(self, user, posted_message):
        """Send a DM to the user with a link to the posted message"""
        try:
            if posted_message:
                message_link = f"https://discord.com/channels/{posted_message.guild.id}/{posted_message.channel.id}/{posted_message.id}"
                completion_message = f"Your success has been posted! {message_link}"
                await user.send(completion_message)
                self.logger.info(f'Sent completion DM to {user.name} with link')
            else:
                await user.send("Your success has been posted!")
                self.logger.info(f'Sent completion DM to {user.name} without link')
        except discord.errors.Forbidden:
            self.logger.warning(f'Cannot send DM to {user.name} - DMs may be disabled')
        except Exception as e:
            self.logger.error(f'Error sending completion DM to {user.name}: {str(e)}')
    
    async def get_or_create_webhook(self, channel):
        """Get existing webhook or create a new one for the channel"""
        try:
            # Check if we already have a webhook for this channel
            webhooks = await channel.webhooks()
            
            # Look for our bot's webhook
            for webhook in webhooks:
                if webhook.name == "Watermark Bot Webhook":
                    return webhook
            
            # Create a new webhook if none exists
            webhook = await channel.create_webhook(
                name="Watermark Bot Webhook",
                reason="For sending watermarked images as original users"
            )
            self.logger.info(f'Created new webhook for channel {channel.name}')
            return webhook
            
        except discord.errors.Forbidden:
            self.logger.warning(f'No permission to create webhook in {channel.name}')
            return None
        except Exception as e:
            self.logger.error(f'Error managing webhook for {channel.name}: {str(e)}')
            return None
    
    def get_user_avatar_url(self, user):
        """Get the best available avatar URL for a user"""
        try:
            # Try different avatar sources in order of preference
            if user.avatar:
                # User has a custom avatar
                avatar_url = user.avatar.url
                self.logger.info(f'Using custom avatar for {user.name}: {avatar_url}')
                return str(avatar_url)
            elif hasattr(user, 'guild_avatar') and user.guild_avatar:
                # User has a guild-specific avatar
                avatar_url = user.guild_avatar.url
                self.logger.info(f'Using guild avatar for {user.name}: {avatar_url}')
                return str(avatar_url)
            else:
                # Fall back to default avatar
                avatar_url = user.default_avatar.url
                self.logger.info(f'Using default avatar for {user.name}: {avatar_url}')
                return str(avatar_url)
        except Exception as e:
            self.logger.error(f'Error getting avatar URL for {user.name}: {str(e)}')
            # Ultimate fallback - return None and let Discord handle it
            return None
    
    async def on_error(self, event, *args, **kwargs):
        """Handle errors"""
        self.logger.error(f'Error in event {event}: {args}, {kwargs}')
    
    @commands.command(name='status')
    async def status_command(self, ctx):
        """Check bot status"""
        embed = discord.Embed(
            title="Watermark Bot Status",
            description="Bot is running and monitoring for images!",
            color=0x0099ff
        )
        embed.add_field(
            name="Target Channel", 
            value=f"<#{self.target_channel_id}>", 
            inline=False
        )
        embed.add_field(
            name="Commands", 
            value="• Images posted will be automatically watermarked\n• Use `!status` to check bot status", 
            inline=False
        )
        embed.set_footer(text="Watermark Bot - Ready to process images!")
        
        await ctx.send(embed=embed)
    
    @commands.command(name='ping')
    async def ping_command(self, ctx):
        """Simple ping command"""
        latency = round(self.latency * 1000)
        await ctx.send(f'Pong! Latency: {latency}ms')


async def create_bot(token: str, channel_id: int, watermark_image_path: str = None, watermark_text: str = "WATERMARK BOT", watermark_opacity: int = 128, watermark_spacing: int = 50, max_watermark_size_ratio: float = 0.15, max_file_size_mb: float = 8.0, original_image_channel_id: Optional[int] = None) -> WatermarkBot:
    """
    Create and return a configured bot instance
    
    Args:
        token: Discord bot token
        channel_id: Target channel ID to monitor
        watermark_image_path: Path to watermark image file
        watermark_text: Text to use for watermarking (fallback)
        watermark_opacity: Opacity of the watermark (0-255)
        watermark_spacing: Spacing between repeated watermarks
        max_watermark_size_ratio: Maximum watermark size as ratio of image size
        max_file_size_mb: Maximum file size in MB for Discord webhooks
        original_image_channel_id: Optional channel ID for sending original images before watermarking
        
    Returns:
        WatermarkBot instance
    """
    bot = WatermarkBot(channel_id, watermark_image_path, watermark_text, watermark_opacity, watermark_spacing, max_watermark_size_ratio, max_file_size_mb, original_image_channel_id)
    return bot
