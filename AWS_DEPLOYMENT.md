# AWS Deployment Guide

This guide explains the differences between local and AWS deployment and how to prevent crashes.

## Why It Crashes on AWS But Not Locally

### 1. **Memory Constraints**
- **Local**: Your machine likely has 8GB+ RAM with flexible memory allocation
- **AWS**: Container strictly limited to 1GB RAM (was 512MB)
- **Large Images**: 30MB images can use 800MB+ memory during processing

### 2. **CPU Performance**
- **Local**: Dedicated CPU cores with full performance
- **AWS**: Shared/burst CPU performance, slower processing

### 3. **I/O and Network**
- **Local**: Fast SSD storage and high-speed internet
- **AWS**: Network latency and EBS storage limitations

## AWS-Specific Optimizations

### Memory Management
- Increased Docker memory limit to 1GB
- AWS-specific memory monitoring with warnings at 800MB
- Automatic garbage collection on high memory usage
- Configurable input size limit (set `MAX_PROCESSING_SIZE_MB=30` on AWS, default 50)

### Timeout Adjustments
- **AWS**: 2-minute timeout per image
- **Local**: 3-minute timeout per image
- Faster failure detection prevents resource exhaustion

### Resource Limits
```yaml
deploy:
  resources:
    limits:
      cpus: '1.0'       # Increased from 0.5
      memory: 1G        # Increased from 512M
    reservations:
      cpus: '0.2'
      memory: 256M
```

## Deployment Steps

### 1. Copy AWS Environment
```bash
cp .env.example .env
# Edit .env with your Discord token and channel ID, and set AWS_DEPLOYMENT=true
```

### 2. Build and Deploy
```bash
docker-compose build --no-cache
docker-compose up -d
```

### 3. Monitor Logs
```bash
docker-compose logs -f
```

### 4. Look for These AWS-Specific Log Messages
- `High memory usage on AWS: XXXXmb`
- `Image too large: XXMB (limit: XXMB)`
- `Processing timeout for filename (>120 seconds)`

## AWS Instance Recommendations

### Minimum Requirements
- **Instance Type**: t3.medium or larger
- **Memory**: 4GB+ (to allow 1GB for container + OS overhead)
- **vCPUs**: 2+ cores
- **Storage**: 20GB EBS (gp3 for better I/O)

### Production Recommendations
- **Instance Type**: t3.large
- **Memory**: 8GB
- **vCPUs**: 2 cores
- **Auto Scaling**: Use ECS/Fargate for automatic scaling

## Troubleshooting

### Container Keeps Crashing
1. Check memory usage: `docker stats`
2. Increase instance size or memory limits
3. Reduce MAX_PROCESSING_SIZE_MB in .env

### Images Taking Too Long
1. Check CPU credits (for burstable instances)
2. Consider upgrading to c5/m5 instances for consistent CPU
3. Lower `PROCESSING_TIMEOUT_SECONDS` if needed

### Out of Memory Errors
1. Reduce MAX_PROCESSING_SIZE_MB to 20MB or lower
2. Check for memory leaks in logs
3. Monitor with `docker-compose logs | grep "Memory usage"`

## Environment Variables for AWS

```bash
# Required
DISCORD_TOKEN=your_bot_token
DISCORD_CHANNEL_ID=your_channel_id

# AWS Optimizations
AWS_DEPLOYMENT=true
MAX_PROCESSING_SIZE_MB=30    # Lower than local (50MB)
MAX_FILE_SIZE_MB=3.0

# Optional Tuning
WATERMARK_OPACITY=128
WATERMARK_MAX_SIZE_RATIO=0.4
LOG_LEVEL=INFO
```
