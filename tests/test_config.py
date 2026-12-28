"""
Test for configuration
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dotenv import dotenv_values

from src.utils.config import PROJECT_ROOT, Config, fill_template, load_env_file

REQUIRED = {'DISCORD_TOKEN': 'token', 'DISCORD_CHANNEL_ID': '123'}


def load(**env):
    with patch.dict(os.environ, {**REQUIRED, **env}, clear=True):
        config = Config()
        return config, config.validate()


class TestConfig(unittest.TestCase):
    """Test cases for Config"""

    def test_only_token_and_channel_are_required(self):
        self.assertEqual(load()[1], [])
        self.assertEqual(
            load(DISCORD_TOKEN='', DISCORD_CHANNEL_ID='')[1],
            ['DISCORD_TOKEN is required', 'DISCORD_CHANNEL_ID is required']
        )

    def test_bad_number_is_reported(self):
        self.assertIn('WATERMARK_OPACITY', load(WATERMARK_OPACITY='half')[1][0])

    def test_bad_original_channel_does_not_stop_the_bot(self):
        config, errors = load(ORIGINAL_IMAGE_CHANNEL_ID='abc')
        self.assertIsNone(config.original_image_channel_id)
        self.assertEqual(errors, [])

    def test_watermark_image_path(self):
        self.assertIsNone(load()[0].watermark_image_path)
        self.assertEqual(
            load(WATERMARK_IMAGE_PATH='assets/watermark.png')[0].watermark_image_path,
            str(PROJECT_ROOT / 'assets' / 'watermark.png')
        )
        absolute = str(PROJECT_ROOT / 'logo.png')
        self.assertEqual(load(WATERMARK_IMAGE_PATH=absolute)[0].watermark_image_path, absolute)

    def test_load_env_file(self):
        """.env wins over config/.env, and variables that are already set win over both"""
        with tempfile.TemporaryDirectory() as folder, patch('src.utils.config.PROJECT_ROOT', Path(folder)):
            (Path(folder) / 'config').mkdir()
            (Path(folder) / 'config' / '.env').write_text('WATERMARK_TEXT=nested\n')
            with patch.dict(os.environ, {}, clear=True):
                load_env_file()
                self.assertEqual(os.environ['WATERMARK_TEXT'], 'nested')
            (Path(folder) / '.env').write_text('WATERMARK_TEXT=root\nLOG_LEVEL=DEBUG\n')
            with patch.dict(os.environ, {'LOG_LEVEL': 'ERROR'}, clear=True):
                load_env_file()
                self.assertEqual(os.environ['WATERMARK_TEXT'], 'root')
                self.assertEqual(os.environ['LOG_LEVEL'], 'ERROR')

    def test_example_file_matches_defaults(self):
        """Settings in .env.example only differ from the defaults where intended"""
        example = {k: v for k, v in dotenv_values(PROJECT_ROOT / '.env.example').items() if k not in REQUIRED}
        defaults, from_example = vars(load()[0]), vars(load(**example)[0])
        different = {key for key in defaults if (defaults[key] or None) != (from_example[key] or None)}
        self.assertEqual(different, {'watermark_image_path', 'watermark_spacing', 'max_watermark_size_ratio'})

    def test_fill_template_leaves_user_placeholders_alone(self):
        self.assertEqual(
            fill_template('{content} by {author} {other}', content='{author}', author='<@1>'),
            '{author} by <@1> {other}'
        )


if __name__ == '__main__':
    unittest.main()
