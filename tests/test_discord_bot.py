"""
Test for the Discord bot, using fake Discord objects
"""

import io
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from PIL import Image

from src.bot.discord_bot import WatermarkBot
from src.utils.config import Config


def make_bot(**env):
    env = {
        'DISCORD_TOKEN': 'token', 'DISCORD_CHANNEL_ID': '1', 'ORIGINAL_IMAGE_CHANNEL_ID': '2',
        'WATERMARK_IMAGE_PATH': 'assets/watermark.png', **env
    }
    with patch.dict(os.environ, env, clear=True):
        return WatermarkBot(Config())


def make_channel(channel_id):
    webhook = MagicMock()
    webhook.name = 'Watermark Bot Webhook'
    webhook.send = AsyncMock(return_value=SimpleNamespace(
        guild=SimpleNamespace(id=7), channel=SimpleNamespace(id=channel_id), id=9
    ))
    channel = MagicMock(id=channel_id)
    channel.webhooks = AsyncMock(return_value=[webhook])
    channel.create_webhook = AsyncMock(return_value=webhook)
    return channel, webhook


class TestDiscordBot(unittest.IsolatedAsyncioTestCase):
    """Test cases for posting images"""

    async def post(self, content='', **env):
        bot = make_bot(**env)
        channel, webhook = make_channel(1)
        originals, originals_webhook = make_channel(2)
        bot.get_channel = lambda channel_id: originals

        author = MagicMock(bot=False, mention='<@5>', display_name='Ann', id=5)
        author.__str__ = lambda _: 'ann'
        author.send = AsyncMock()
        message = MagicMock(webhook_id=None, author=author, channel=channel, content=content)
        message.delete = AsyncMock()
        message.attachments = [SimpleNamespace(filename='win.png', url='https://example.com/win.png')]

        image = io.BytesIO()
        Image.new('RGB', (200, 200), 'red').save(image, format='PNG')
        response = MagicMock(status=200, read=AsyncMock(return_value=image.getvalue()))
        session = MagicMock()
        session.get.return_value.__aenter__ = AsyncMock(return_value=response)
        with patch('src.bot.discord_bot.aiohttp.ClientSession') as client:
            client.return_value.__aenter__ = AsyncMock(return_value=session)
            await bot.on_message(message)
        return SimpleNamespace(
            message=message, channel=channel, sent=webhook.send.await_args.kwargs,
            original=originals_webhook.send.await_args.kwargs,
            dms=[call.args[0] for call in author.send.await_args_list]
        )

    async def test_default_messages(self):
        result = await self.post()
        self.assertEqual(result.sent['content'], 'Success from <@5>!')
        self.assertEqual(result.sent['username'], 'Watermark Bot')
        self.assertEqual(result.sent['files'][0].filename, 'win_watermarked.png')
        self.assertEqual(result.original['content'], 'Original upload submitted by Ann (ann) (5)!')
        self.assertEqual(result.dms, [
            'Processing your success post...',
            'Your success has been posted! https://discord.com/channels/7/1/9'
        ])
        result.message.delete.assert_awaited_once()

    async def test_default_messages_with_text(self):
        result = await self.post('Big win')
        self.assertEqual(result.sent['content'], 'Big win - Success from <@5>!')
        self.assertEqual(result.original['content'], 'Big win\nOriginal upload submitted by Ann (ann) (5)!')

    async def test_custom_settings(self):
        result = await self.post(
            'Big win', SUCCESS_MESSAGE_WITH_TEXT=r'{author}:\n{content}', WEBHOOK_USERNAME='My Bot',
            WEBHOOK_AVATAR_URL='', WEBHOOK_NAME='My Webhook', WATERMARKED_FILENAME_SUFFIX='_wm',
            PROCESSING_DM='', COMPLETION_DM='', DELETE_ORIGINAL_MESSAGE='false'
        )
        self.assertEqual(result.sent['content'], '<@5>:\nBig win')
        self.assertEqual(result.sent['username'], 'My Bot')
        self.assertIsNone(result.sent['avatar_url'])
        self.assertEqual(result.sent['files'][0].filename, 'win_wm.png')
        self.assertEqual(result.channel.create_webhook.await_args.kwargs['name'], 'My Webhook')
        self.assertEqual(result.dms, [])
        result.message.delete.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
