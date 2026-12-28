"""
Test for main module
"""

import asyncio
import os
import unittest
from unittest.mock import patch

from main import main


class TestMain(unittest.TestCase):
    """Test cases for main function"""

    @patch('main.load_env_file')
    @patch('main.WatermarkBot')
    def test_main_does_not_start_without_token(self, mock_bot, _):
        with patch.dict(os.environ, {'DISCORD_CHANNEL_ID': '123'}, clear=True):
            with self.assertLogs('main', 'ERROR') as logs:
                asyncio.run(main())
        mock_bot.assert_not_called()
        self.assertIn('DISCORD_TOKEN is required', '\n'.join(logs.output))


if __name__ == '__main__':
    unittest.main()
