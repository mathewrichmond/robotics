#!/bin/bash
# Test capability registration and mission dispatch

set -e

echo "Testing capability-based mission dispatch flow..."

# Wait for dispatch service
echo "Waiting for dispatch service..."
until curl -s http://localhost:5000/health > /dev/null 2>&1; do
    sleep 1
done
echo "Dispatch service ready"

# Submit a test mission
echo ""
echo "Submitting test mission: 'Check if TV is on'"
curl -X POST http://localhost:5000/api/v1/missions \
    -H "Content-Type: application/json" \
    -d '{
        "command": "Check if TV is on",
        "required_capabilities": ["pan_tilt_camera", "stereo_vision"],
        "priority": 3
    }' | jq

echo ""
echo "Querying registered robots..."
curl -s http://localhost:5000/api/v1/robots | jq

echo ""
echo "Test complete!"
