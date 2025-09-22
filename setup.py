#!/usr/bin/env python3
"""
Setup script for Discord Watermark Bot
"""

import os
import shutil


def setup_bot():
    """Setup the bot configuration"""
    print("🤖 Discord Watermark Bot Setup")
    print("=" * 40)
    
    # Check if .env already exists
    env_path = 'config/.env'
    if os.path.exists(env_path):
        response = input("Configuration file already exists. Overwrite? (y/N): ")
        if response.lower() != 'y':
            print("Setup cancelled.")
            return
    
    # Copy example file
    shutil.copy('config/.env.example', env_path)
    print(f"✅ Created {env_path}")
    
    print("\n📝 Please edit config/.env with your bot settings:")
    print("   1. DISCORD_TOKEN - Your Discord bot token")
    print("   2. DISCORD_CHANNEL_ID - The channel ID to monitor")
    print("   3. WATERMARK_TEXT - Text to add to images (optional)")
    
    print("\n🔧 How to get these values:")
    print("   Discord Token:")
    print("   1. Go to https://discord.com/developers/applications")
    print("   2. Create a new application or select existing one")
    print("   3. Go to 'Bot' section")
    print("   4. Copy the token")
    print("")
    print("   Channel ID:")
    print("   1. Enable Developer Mode in Discord (User Settings > Advanced)")
    print("   2. Right-click on the target channel")
    print("   3. Select 'Copy ID'")
    
    print(f"\n🚀 After configuration, run: python main.py")


if __name__ == "__main__":
    setup_bot()
