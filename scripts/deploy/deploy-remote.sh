#!/bin/bash
# Deploy robotics platform to remote host

set -e

if [ $# -lt 1 ]; then
    echo "Usage: $0 <host> [service]"
    echo "Examples:"
    echo "  $0 jetson-01.local           # Deploy all to robot"
    echo "  $0 server-01 dispatch twin   # Deploy specific services to server"
    exit 1
fi

HOST=$1
shift
SERVICES=$@

if [ -z "$SERVICES" ]; then
    SERVICES="zenoh-router dispatch twin logging visualization"
fi

echo "Deploying to $HOST: $SERVICES"

# Copy project files
echo "Copying project files..."
rsync -avz --exclude='data' --exclude='.git' --exclude='*.pyc' \
    ./ $HOST:~/robotics/

# Build and start services
echo "Building and starting services..."
ssh $HOST "cd ~/robotics && docker-compose pull && docker-compose up -d $SERVICES"

echo "Deployment complete!"
echo "Check status: ssh $HOST 'cd ~/robotics && docker-compose ps'"
