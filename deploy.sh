#!/bin/bash

# GGM Web App Deployment Script
# Starts the web interface for managing GGM configuration

set -e

echo "🚀 Starting GGM Web App..."

# Check required tools
command -v docker >/dev/null 2>&1 || { echo "❌ Docker is required but not installed."; exit 1; }
command -v docker-compose >/dev/null 2>&1 || command -v docker compose >/dev/null 2>&1 || { echo "❌ Docker Compose is required but not installed."; exit 1; }

# Ensure GGM config directory exists
echo "📁 Checking GGM config directory..."
mkdir -p ~/.config/ggm

# Initialize config if it doesn't exist
if [ ! -f ~/.config/ggm/config.json ]; then
    echo "📝 Creating initial config.json..."
    echo '{"accounts": {}, "folder_rules": [], "global_settings": {}}' > ~/.config/ggm/config.json
fi

# Use docker-compose or docker compose
if command -v docker-compose >/dev/null 2>&1; then
    COMPOSE_CMD="docker-compose"
else
    COMPOSE_CMD="docker compose"
fi

# Stop any existing services
echo "🛑 Stopping any existing services..."
$COMPOSE_CMD down --remove-orphans 2>/dev/null || true

# Build and start services
echo "🏗️ Building and starting services..."
$COMPOSE_CMD up -d --build

# Wait for backend to be ready
echo "⏳ Waiting for backend to be ready..."
for i in {1..30}; do
    if curl -sf http://localhost:8000/ > /dev/null 2>&1; then
        break
    fi
    sleep 1
done

echo ""
echo "✅ GGM Web App is ready!"
echo ""
echo "📍 Access URLs:"
echo "   🔧 API:      http://localhost:8000"
echo "   📚 API Docs: http://localhost:8000/docs"
echo "   🌐 Frontend: http://localhost:3000"
echo ""
echo "🛠️ Commands:"
echo "   📋 View logs:  $COMPOSE_CMD logs -f"
echo "   🛑 Stop:       $COMPOSE_CMD down"
echo "   🔄 Restart:    $COMPOSE_CMD restart"
echo ""
echo "💡 Your GGM config is stored at: ~/.config/ggm/config.json"
