"""
Test for main module
"""

import unittest
from unittest.mock import patch
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from main import main


class TestMain(unittest.TestCase):
    """Test cases for main function"""
    
    @patch('builtins.print')
    def test_main_prints_welcome(self, mock_print):
        """Test that main function prints welcome message"""
        main()
        
        # Check that print was called with expected messages
        mock_print.assert_any_call("Welcome to Watermark Bot!")
        mock_print.assert_any_call("Bot is starting...")


if __name__ == '__main__':
    unittest.main()
