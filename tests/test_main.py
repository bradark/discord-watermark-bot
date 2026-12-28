"""
Test for main module
"""

import asyncio
import os
import unittest
from unittest.mock import AsyncMock, patch

import main as main_module

REQUIRED = {'DISCORD_TOKEN': 'secret-token', 'DISCORD_CHANNEL_ID': '123'}


@patch('main.load_env_file')
@patch('main.WatermarkBot')
class TestMain(unittest.TestCase):
    """Test cases for starting the bot"""

    def run_main(self, **env):
        with patch.dict(os.environ, env, clear=True), self.assertLogs('main', 'INFO') as logs:
            asyncio.run(main_module.main())
        return '\n'.join(logs.output)

    def test_does_not_start_without_token(self, mock_bot, _):
        logs = self.run_main(DISCORD_CHANNEL_ID='123')
        mock_bot.assert_not_called()
        self.assertIn('DISCORD_TOKEN is required', logs)

    def test_starts_without_logging_the_token(self, mock_bot, _):
        mock_bot.return_value.start = AsyncMock()
        logs = self.run_main(**REQUIRED, WATERMARK_IMAGE_BASE64='aW1hZ2U=')
        mock_bot.return_value.start.assert_awaited_once_with('secret-token')
        self.assertIn('from WATERMARK_IMAGE_BASE64', logs)
        self.assertNotIn('secret-token', logs)

    def test_crash_is_reported(self, mock_bot, _):
        mock_bot.return_value.start = AsyncMock(side_effect=RuntimeError('no connection'))
        with patch.dict(os.environ, REQUIRED, clear=True), patch('builtins.print') as mock_print:
            main_module.run_bot()
        mock_print.assert_called_once_with('Bot crashed: no connection')

    def test_keyboard_interrupt(self, mock_bot, _):
        mock_bot.return_value.start = AsyncMock(side_effect=KeyboardInterrupt)
        with patch.dict(os.environ, REQUIRED, clear=True), patch('builtins.print') as mock_print:
            main_module.run_bot()
        mock_print.assert_called_once_with('\nBot stopped by user')


if __name__ == '__main__':
    unittest.main()
