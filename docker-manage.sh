#!/bin/bash

# Watermark Bot Docker Management Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is running
check_docker() {
    if ! docker info >/dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
}

# Check if .env file exists
check_env() {
    if [ ! -f ".env" ]; then
        print_warning ".env file not found. Creating from template..."
        cp .env.example .env
        print_warning "Please edit .env file with your Discord bot token and channel ID"
        return 1
    fi
    return 0
}

# Build the Docker image
build() {
    print_status "Building Watermark Bot Docker image..."
    docker build -t watermark-bot:latest .
    print_success "Docker image built successfully!"
}

# Run the bot using docker-compose
start() {
    print_status "Starting Watermark Bot..."
    check_docker
    if ! check_env; then
        print_error "Please configure .env file before starting the bot"
        exit 1
    fi
    
    docker-compose up -d
    print_success "Watermark Bot started successfully!"
    print_status "Use './docker-manage.sh logs' to view logs"
}

# Stop the bot
stop() {
    print_status "Stopping Watermark Bot..."
    docker-compose down
    print_success "Watermark Bot stopped successfully!"
}

# Restart the bot
restart() {
    print_status "Restarting Watermark Bot..."
    stop
    start
}

# View logs
logs() {
    print_status "Showing Watermark Bot logs (Ctrl+C to exit)..."
    docker-compose logs -f watermark-bot
}

# Show status
status() {
    print_status "Watermark Bot status:"
    docker-compose ps
}

# Clean up (remove containers and images)
clean() {
    print_warning "This will remove all Watermark Bot containers and images!"
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "Cleaning up..."
        docker-compose down --rmi all --volumes --remove-orphans
        print_success "Cleanup completed!"
    else
        print_status "Cleanup cancelled"
    fi
}

# Update (rebuild and restart)
update() {
    print_status "Updating Watermark Bot..."
    stop
    build
    start
    print_success "Watermark Bot updated successfully!"
}

# Show help
help() {
    echo "Watermark Bot Docker Management Script"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  build      Build the Docker image"
    echo "  start      Start the bot (docker-compose up -d)"
    echo "  stop       Stop the bot (docker-compose down)"
    echo "  restart    Restart the bot"
    echo "  logs       Show and follow logs"
    echo "  status     Show container status"
    echo "  update     Rebuild and restart the bot"
    echo "  clean      Remove all containers and images"
    echo "  help       Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 start"
    echo "  $0 logs"
    echo "  $0 restart"
}

# Main script logic
case "$1" in
    build)
        check_docker
        build
        ;;
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    logs)
        logs
        ;;
    status)
        status
        ;;
    update)
        update
        ;;
    clean)
        clean
        ;;
    help|--help|-h|"")
        help
        ;;
    *)
        print_error "Unknown command: $1"
        help
        exit 1
        ;;
esac
