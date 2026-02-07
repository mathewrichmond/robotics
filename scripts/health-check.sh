#!/bin/bash
# Health check for robotics platform services

set -e

echo "=== Robotics Platform Health Check ==="
echo ""

# Check Zenoh router
echo "Checking Zenoh router..."
if docker ps | grep -q zenoh-router; then
    echo "✓ Zenoh router running"
else
    echo "✗ Zenoh router not running"
fi

# Check core services
SERVICES=("dispatch" "twin" "logging" "visualization")
for service in "${SERVICES[@]}"; do
    echo "Checking $service..."
    if docker ps | grep -q $service; then
        echo "✓ $service running"
    else
        echo "✗ $service not running"
    fi
done

# Check API endpoints
echo ""
echo "Checking API endpoints..."
if curl -s http://localhost:5000/health > /dev/null 2>&1; then
    echo "✓ Dispatch API responding"
else
    echo "✗ Dispatch API not responding"
fi

if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "✓ Visualization API responding"
else
    echo "✗ Visualization API not responding"
fi

# Check registered robots
echo ""
echo "Registered robots:"
curl -s http://localhost:5000/api/v1/robots 2>/dev/null | jq -r '.robots[] | "  - \(.robot_id): \(.capabilities | join(", "))"' || echo "  (none)"

echo ""
echo "Health check complete!"
