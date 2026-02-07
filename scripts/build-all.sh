#!/bin/bash
# Build all Docker images with multi-arch support

set -e

PLATFORMS="linux/amd64,linux/arm64"
PUSH=${PUSH:-false}

echo "Building robotics platform images..."
echo "Platforms: $PLATFORMS"
echo "Push to registry: $PUSH"

# Setup buildx
docker buildx create --name robotics-builder --use || docker buildx use robotics-builder

# Build services
SERVICES=(
    "zenoh"
    "services/dispatch"
    "services/twin"
    "services/training"
    "services/logging"
    "services/planning"
    "services/visualization"
)

for service in "${SERVICES[@]}"; do
    name=$(basename $service)
    echo "Building robotics/$name:latest..."
    
    if [ "$PUSH" = "true" ]; then
        docker buildx build \
            --platform $PLATFORMS \
            --tag robotics/$name:latest \
            --push \
            $service
    else
        docker buildx build \
            --platform $PLATFORMS \
            --tag robotics/$name:latest \
            --load \
            $service
    fi
done

echo "Build complete!"
