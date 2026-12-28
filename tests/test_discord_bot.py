"""
Test for the Discord bot, using fake Discord objects
"""

import io
import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord
from PIL import Image

from src.bot.discord_bot import WatermarkBot
from src.utils.config import Config

FORBIDDEN = discord.errors.Forbidden(MagicMock(status=403), 'no permission')
NOT_FOUND = discord.errors.NotFound(MagicMock(status=404), 'gone')


def png():
    image = io.BytesIO()
    Image.new('RGB', (200, 200), 'red').save(image, format='PNG')
    return image.getvalue()


def posted(channel_id):
    return SimpleNamespace(guild=SimpleNamespace(id=7), channel=SimpleNamespace(id=channel_id), id=9)


def make_channel(channel_id):
    webhook = MagicMock()
    webhook.name = 'Watermark Bot'
    webhook.send = AsyncMock(return_value=posted(channel_id))
    channel = MagicMock(id=channel_id, webhook=webhook)
    channel.webhooks = AsyncMock(return_value=[webhook])
    channel.create_webhook = AsyncMock(return_value=webhook)
    channel.send = AsyncMock(return_value=posted(channel_id))
    return channel


class TestDiscordBot(unittest.IsolatedAsyncioTestCase):
    """Test cases for handling messages"""

    def setUp(self):
        self.channel = make_channel(1)
        self.originals = make_channel(2)
        self.author = MagicMock(bot=False, mention='<@5>', display_name='Ann', id=5)
        self.author.__str__ = lambda _: 'ann'
        self.author.send = AsyncMock()
        self.message = MagicMock(webhook_id=None, author=self.author, channel=self.channel, content='')
        self.message.delete = AsyncMock()
        self.attach('win.png')
        self.response = MagicMock(status=200, read=AsyncMock(return_value=png()))

    def attach(self, *filenames):
        self.message.attachments = [SimpleNamespace(filename=f, url=f'https://example.com/{f}') for f in filenames]

    def make_bot(self, **env):
        env = {
            'DISCORD_TOKEN': 'token', 'DISCORD_CHANNEL_ID': '1', 'ORIGINAL_IMAGE_CHANNEL_ID': '2',
            'WATERMARK_IMAGE_PATH': 'assets/watermark.png', **env
        }
        with patch.dict(os.environ, env, clear=True):
            bot = WatermarkBot(Config())
        bot.get_channel = {1: self.channel, 2: self.originals}.get
        return bot

    async def post(self, **env):
        bot = self.make_bot(**env)
        session = MagicMock()
        session.get.return_value.__aenter__ = AsyncMock(return_value=self.response)
        with patch('src.bot.discord_bot.aiohttp.ClientSession') as client:
            client.return_value.__aenter__ = AsyncMock(return_value=session)
            await bot.on_message(self.message)

    @property
    def sent(self):
        return self.channel.webhook.send.await_args.kwargs

    @property
    def dms(self):
        return [call.args[0] for call in self.author.send.await_args_list]

    def assert_nothing_posted(self):
        self.channel.webhook.send.assert_not_awaited()
        self.channel.send.assert_not_awaited()

    # Normal posts

    async def test_default_messages(self):
        await self.post()
        self.assertEqual(self.sent['content'], 'Success from <@5>!')
        self.assertEqual(self.sent['files'][0].filename, 'win_watermarked.png')
        self.assertNotIn('username', self.sent)
        self.assertNotIn('avatar_url', self.sent)
        original = self.originals.webhook.send.await_args.kwargs
        self.assertEqual(original['content'], 'Original upload submitted by Ann (ann) (5)!')
        self.assertEqual(original['files'][0].fp.getvalue(), png())
        self.assertEqual(self.dms, [
            'Processing your success post...',
            'Your success has been posted! https://discord.com/channels/7/1/9'
        ])
        self.message.delete.assert_awaited_once()

    async def test_default_messages_with_text(self):
        self.message.content = 'Big win'
        await self.post()
        self.assertEqual(self.sent['content'], 'Big win - Success from <@5>!')
        self.assertEqual(
            self.originals.webhook.send.await_args.kwargs['content'],
            'Big win\nOriginal upload submitted by Ann (ann) (5)!'
        )

    async def test_custom_settings(self):
        self.message.content = 'Big win'
        await self.post(
            SUCCESS_MESSAGE_WITH_TEXT=r'{author}:\n{content}', WEBHOOK_USERNAME='My Bot',
            WEBHOOK_AVATAR_URL='https://example.com/me.png', WEBHOOK_NAME='My Webhook',
            WATERMARKED_FILENAME_SUFFIX='_wm', PROCESSING_DM='', COMPLETION_DM='',
            DELETE_ORIGINAL_MESSAGE='false', ORIGINAL_IMAGE_CHANNEL_ID=''
        )
        self.assertEqual(self.sent['content'], '<@5>:\nBig win')
        self.assertEqual(self.sent['username'], 'My Bot')
        self.assertEqual(self.sent['avatar_url'], 'https://example.com/me.png')
        self.assertEqual(self.sent['files'][0].filename, 'win_wm.png')
        self.assertEqual(self.channel.create_webhook.await_args.kwargs['name'], 'My Webhook')
        self.assertEqual(self.dms, [])
        self.message.delete.assert_not_awaited()
        self.originals.webhook.send.assert_not_awaited()

    async def test_more_than_ten_images_are_split(self):
        self.attach(*[f'{i}.png' for i in range(12)])
        await self.post()
        first, second = [call.kwargs for call in self.channel.webhook.send.await_args_list]
        self.assertEqual((len(first['files']), len(second['files'])), (10, 2))
        self.assertIn('content', first)
        self.assertNotIn('content', second)

    # Ignored messages

    async def test_ignored_messages(self):
        cases = {
            'webhook': lambda: setattr(self.message, 'webhook_id', 3),
            'bot': lambda: setattr(self.author, 'bot', True),
            'other channel': lambda: setattr(self.message, 'channel', make_channel(8)),
            'no images': lambda: self.attach('notes.txt'),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.setUp()
                change()
                await self.post()
                self.message.delete.assert_not_awaited()
                self.assert_nothing_posted()

    # Failures

    async def test_original_message_cannot_be_deleted(self):
        for error in (FORBIDDEN, NOT_FOUND):
            with self.subTest(type(error).__name__):
                self.message.delete.side_effect = error
                await self.post()
                self.assert_nothing_posted()

    async def test_download_fails(self):
        self.response.status = 404
        await self.post()
        self.assert_nothing_posted()
        self.response.status = 200
        self.response.read.side_effect = OSError('reset')
        await self.post()
        self.assert_nothing_posted()

    async def test_images_that_cannot_be_processed_are_skipped(self):
        self.response.read.return_value = b'not an image'
        await self.post()
        self.assert_nothing_posted()
        self.response.read.return_value = png()
        await self.post(MAX_PROCESSING_SIZE_MB='0.00001')
        self.assert_nothing_posted()

    async def test_processing_error_and_timeout(self):
        with patch('src.bot.discord_bot.ImageProcessor.add_watermark', side_effect=ValueError('bad')):
            await self.post()
        self.assert_nothing_posted()
        with patch('src.bot.discord_bot.ImageProcessor.add_watermark', side_effect=lambda *a, **k: time.sleep(0.2)):
            await self.post(PROCESSING_TIMEOUT_SECONDS='0.01')
        self.assert_nothing_posted()

    async def test_posts_as_the_bot_when_webhooks_fail(self):
        cases = {
            'no permission': (self.channel.webhooks, FORBIDDEN),
            'lookup error': (self.channel.webhooks, OSError('down')),
            'send error': (self.channel.webhook.send, OSError('down')),
        }
        for name, (method, error) in cases.items():
            with self.subTest(name):
                self.channel.send.reset_mock()
                method.side_effect = error
                await self.post()
                self.channel.send.assert_awaited_once()
                self.assertEqual(len(self.channel.send.await_args.kwargs['files'][0].fp.getvalue()) > 0, True)
                method.side_effect = None

    async def test_error_message_when_nothing_can_be_sent(self):
        self.channel.webhook.send.side_effect = OSError('down')
        self.channel.send.side_effect = [OSError('too big'), None]
        await self.post()
        self.assertEqual(
            self.channel.send.await_args.kwargs['content'], 'Error processing images from <@5>: too big'
        )
        self.assertEqual(self.dms, ['Processing your success post...'])
        self.channel.send.side_effect = OSError('still down')
        await self.post()  # Must not raise

    async def test_originals_failure_does_not_stop_the_post(self):
        self.originals.webhook.send.side_effect = OSError('down')
        self.originals.send.side_effect = OSError('down')
        await self.post()
        self.channel.webhook.send.assert_awaited_once()
        await self.post(ORIGINAL_IMAGE_CHANNEL_ID='99')
        self.assertEqual(self.channel.webhook.send.await_count, 2)

    async def test_dms_disabled_by_user(self):
        for error in (FORBIDDEN, OSError('down')):
            self.author.send.side_effect = error
            await self.post()
        self.assertEqual(self.channel.webhook.send.await_count, 2)

    async def test_on_ready_reports_channels(self):
        with self.assertLogs('src.bot.discord_bot') as logs:
            await self.make_bot(DISCORD_CHANNEL_ID='99').on_ready()
            await self.make_bot(ORIGINAL_IMAGE_CHANNEL_ID='').on_ready()
        output = '\n'.join(logs.output)
        self.assertIn('Could not find target channel with ID: 99', output)
        self.assertIn('Found original image channel', output)
        self.assertIn('original images will not be reposted', output)


if __name__ == '__main__':
    unittest.main()
