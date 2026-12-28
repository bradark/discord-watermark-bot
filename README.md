# Watermark Bot

A Discord bot that watermarks images posted in a channel. When someone posts images, the bot:

1. Deletes the original message
2. Reposts the original images to a private channel, if you set one
3. Tiles your watermark across each image
4. Posts the watermarked images back to the channel, and messages the poster a link

If the watermark image can't be loaded, the bot adds a text watermark in the corner instead. It supports PNG, JPEG, GIF, BMP and WebP uploads.

## Setup

1. In the [Discord Developer Portal](https://discord.com/developers/applications), create an application, open **Bot**, turn on **Message Content Intent**, and copy the token.
2. Invite the bot to your server with these permissions: View Channels, Send Messages, Attach Files, Manage Messages and Manage Webhooks.
3. Install the bot:

   ```bash
   git clone https://github.com/bradark/discord-watermark-bot.git
   cd discord-watermark-bot
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env
   ```

4. Add your bot token and channel ID to `.env`. Git ignores this file, so your token stays out of the repository. To get a channel ID, turn on **Developer Mode** in Discord's advanced settings, then right-click the channel and copy its ID.
5. Run `python main.py`.

### Docker

After you create `.env`, run `docker compose up -d`. You don't need the virtual environment or `python main.py`.

## Configuration

Every setting is an environment variable. Set them in `.env`, or directly on your hosting service. Variables set on the host win over `.env`.

[`.env.example`](.env.example) lists and explains all of them, including the watermark image, the posted messages, the webhook name and picture, and the size limits. Only `DISCORD_TOKEN` and `DISCORD_CHANNEL_ID` are required.

See the [watermark guide](docs/watermark-guide.md) for help with making and tuning a watermark.

## Tests

```bash
pip install -r requirements-dev.txt
pytest --cov=src --cov=main
```

## License

This project is licensed under the MIT License.
