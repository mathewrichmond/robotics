#!/bin/bash
# Deploy robotics platform locally for development

set -e

echo "Starting robotics platform..."

# Check if Zenoh router is running
if ! docker ps | grep -q zenoh-router; then
    echo "Starting Zenoh router..."
    docker-compose up -d zenoh-router
    sleep 2
fi

# Start core services
echo "Starting core services..."
docker-compose up -d dispatch twin logging visualization

echo "Platform started!"
echo ""
echo "Services:"
echo "  - Dispatch API: http://localhost:5000"
echo "  - Visualization: http://localhost:8080"
echo "  - Zenoh Router: tcp://localhost:7447"
echo ""
echo "Logs: docker-compose logs -f"
echo "Status: docker-compose ps"
