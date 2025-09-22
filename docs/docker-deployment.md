# Docker Deployment Guide

This guide explains how to deploy the Watermark Bot using Docker and Docker Compose.

## Prerequisites

- Docker Engine 20.10+ 
- Docker Compose 2.0+
- Git (to clone the repository)

### Installing Docker

**Windows:**
1. Download [Docker Desktop for Windows](https://docs.docker.com/desktop/windows/install/)
2. Run the installer and follow instructions
3. Restart your computer
4. Verify installation: `docker --version`

**macOS:**
1. Download [Docker Desktop for Mac](https://docs.docker.com/desktop/mac/install/)
2. Install the .dmg file
3. Start Docker Desktop from Applications
4. Verify installation: `docker --version`

**Linux (Ubuntu/Debian):**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
# Log out and back in
docker --version
```

## Quick Start

### 1. Clone and Setup

```bash
git clone https://github.com/bradark/discord-watermark-bot.git
cd discord-watermark-bot
```

### 2. Configure Environment

Copy the environment template:
```bash
cp .env.docker .env
```

Edit `.env` file with your Discord credentials:
```env
DISCORD_TOKEN=your_discord_bot_token_here
DISCORD_CHANNEL_ID=your_channel_id_here
WATERMARK_TEXT=WATERMARK BOT
WATERMARK_OPACITY=128
WATERMARK_SPACING=0
WATERMARK_MAX_SIZE_RATIO=0.4
LOG_LEVEL=INFO
```

### 3. Start the Bot

**Windows:**
```cmd
docker-manage.bat start
```

**Linux/macOS:**
```bash
chmod +x docker-manage.sh
./docker-manage.sh start
```

**Or using Docker Compose directly:**
```bash
docker-compose up -d
```

## Management Scripts

The included management scripts provide easy control over the bot:

### Windows (`docker-manage.bat`)

```cmd
# Start the bot
docker-manage.bat start

# View logs
docker-manage.bat logs

# Stop the bot
docker-manage.bat stop

# Restart the bot
docker-manage.bat restart

# Check status
docker-manage.bat status

# Update (rebuild and restart)
docker-manage.bat update

# Clean up everything
docker-manage.bat clean
```

### Linux/macOS (`docker-manage.sh`)

```bash
# Make executable first
chmod +x docker-manage.sh

# Start the bot
./docker-manage.sh start

# View logs
./docker-manage.sh logs

# Stop the bot
./docker-manage.sh stop

# Restart the bot
./docker-manage.sh restart

# Check status
./docker-manage.sh status

# Update (rebuild and restart)
./docker-manage.sh update

# Clean up everything
./docker-manage.sh clean
```

## Manual Docker Commands

If you prefer manual control:

### Build the Image
```bash
docker build -t watermark-bot:latest .
```

### Run with Docker Compose
```bash
# Start in background
docker-compose up -d

# Start with logs
docker-compose up

# Stop
docker-compose down

# View logs
docker-compose logs -f watermark-bot

# Check status
docker-compose ps
```

### Run with Docker Only
```bash
docker run -d \
  --name watermark-bot \
  --restart unless-stopped \
  --env-file .env \
  -v "$(pwd)/assets:/app/assets:ro" \
  watermark-bot:latest
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DISCORD_TOKEN` | Discord bot token | - | ✅ |
| `DISCORD_CHANNEL_ID` | Target channel ID | - | ✅ |
| `WATERMARK_TEXT` | Text watermark | WATERMARK BOT | ❌ |
| `WATERMARK_OPACITY` | Watermark opacity (0-255) | 128 | ❌ |
| `WATERMARK_SPACING` | Spacing between watermarks | 0 | ❌ |
| `WATERMARK_MAX_SIZE_RATIO` | Max watermark size ratio | 0.4 | ❌ |
| `LOG_LEVEL` | Logging level | INFO | ❌ |

### Volume Mounts

- `./assets:/app/assets:ro` - Watermark images (read-only)
- `./config:/app/config:ro` - Configuration files (read-only)

### Resource Limits

The Docker Compose configuration includes resource limits:
- **CPU Limit:** 0.5 cores
- **Memory Limit:** 512MB
- **CPU Reservation:** 0.1 cores  
- **Memory Reservation:** 128MB

## Monitoring and Logs

### View Live Logs
```bash
# All logs
docker-compose logs -f

# Bot logs only
docker-compose logs -f watermark-bot

# Last 100 lines
docker-compose logs --tail 100 watermark-bot
```

### Container Status
```bash
# Check if running
docker-compose ps

# Detailed container info
docker inspect watermark-bot

# Resource usage
docker stats watermark-bot
```

### Health Checks

The container includes a basic health check that runs every 30 seconds:
```bash
# Check health status
docker inspect --format='{{.State.Health.Status}}' watermark-bot
```

## Troubleshooting

### Common Issues

**1. Permission Denied (Linux/macOS)**
```bash
chmod +x docker-manage.sh
```

**2. Port Already in Use**
```bash
# Find what's using the port
sudo lsof -i :8000

# Kill the process
sudo kill -9 <PID>
```

**3. Docker Daemon Not Running**
```bash
# Start Docker service (Linux)
sudo systemctl start docker

# Start Docker Desktop (Windows/macOS)
```

**4. Environment File Not Found**
```bash
# Copy template
cp .env.docker .env

# Edit with your values
nano .env
```

**5. Image Build Fails**
```bash
# Clean build cache
docker system prune -a

# Rebuild
docker-compose build --no-cache
```

### Debugging

**Enter the container for debugging:**
```bash
docker exec -it watermark-bot /bin/bash
```

**Check container logs:**
```bash
docker logs watermark-bot
```

**Inspect container configuration:**
```bash
docker inspect watermark-bot
```

## Production Deployment

### Security Considerations

1. **Use Docker secrets** for sensitive data in production
2. **Run as non-root user** (already configured)
3. **Use read-only volumes** where possible
4. **Enable Docker's user namespace remapping**
5. **Regular security updates** of base images

### Example Production Setup

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  watermark-bot:
    build: .
    container_name: watermark-bot-prod
    restart: always
    environment:
      - DISCORD_TOKEN_FILE=/run/secrets/discord_token
      - DISCORD_CHANNEL_ID_FILE=/run/secrets/channel_id
    secrets:
      - discord_token
      - channel_id
    volumes:
      - ./assets:/app/assets:ro
    networks:
      - bot-network
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"

secrets:
  discord_token:
    file: ./secrets/discord_token.txt
  channel_id:
    file: ./secrets/channel_id.txt

networks:
  bot-network:
    driver: bridge
```

### Using with Orchestrators

**Docker Swarm:**
```bash
docker stack deploy -c docker-compose.yml watermark-bot
```

**Kubernetes:**
Convert using Kompose:
```bash
kompose convert -f docker-compose.yml
```

## Updates and Maintenance

### Updating the Bot

1. **Pull latest changes:**
   ```bash
   git pull origin main
   ```

2. **Update using script:**
   ```bash
   ./docker-manage.sh update
   ```

3. **Or manually:**
   ```bash
   docker-compose down
   docker-compose build --no-cache
   docker-compose up -d
   ```

### Backup Configuration

```bash
# Backup environment and assets
tar -czf watermark-bot-backup.tar.gz .env assets/ config/
```

### Cleaning Up

```bash
# Remove stopped containers
docker container prune

# Remove unused images
docker image prune

# Remove everything (careful!)
docker system prune -a --volumes
```

## Support

For issues related to:
- **Docker setup:** Check the troubleshooting section above
- **Bot functionality:** See the main README.md
- **Discord API:** Refer to Discord.py documentation

## Performance Tips

1. **Use multi-stage builds** for smaller images
2. **Optimize layer caching** in Dockerfile
3. **Use .dockerignore** to reduce build context
4. **Monitor resource usage** with `docker stats`
5. **Use Docker BuildKit** for faster builds:
   ```bash
   export DOCKER_BUILDKIT=1
   docker build .
   ```
