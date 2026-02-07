# Deployment Guide

This guide covers deploying the robotics platform across different scenarios.

## Prerequisites

- Docker 20.10+ with Buildx support
- Docker Compose V2
- Network connectivity between hosts
- (Optional) NVIDIA GPU with Docker runtime for training/simulation

## Deployment Scenarios

### Scenario 1: Single Development Machine

Run everything on one host for development:

```bash
# 1. Configure environment
cp .env.example .env
# Edit .env: set HOST_ID=dev-laptop, ZENOH_ROUTER=auto

# 2. Start services
docker-compose up -d

# 3. Check health
./scripts/health-check.sh

# 4. Access services
# - Dispatch API: http://localhost:5000
# - Visualization: http://localhost:8080
```

### Scenario 2: Robot + Server (Recommended)

**Server (Cluster Node):**

```bash
# 1. Configure as Zenoh router host
cp config/example-server.env .env
# Edit: HOST_ID=server-01, ZENOH_ROUTER=tcp/0.0.0.0:7447

# 2. Start platform services
docker-compose up -d zenoh-router dispatch twin logging training visualization

# 3. Note server IP for robots
hostname -I
```

**Robot (Target Repo):**

In your target repo (e.g., `jetson-orin-nano`):

```bash
# 1. Configure to connect to server
cp ../robotics/config/example-robot.env .env
# Edit: HOST_ID=jetson-01, ZENOH_ROUTER=tcp/192.168.1.100:7447

# 2. Start robot-specific services (perception, control)
docker-compose up -d
```

### Scenario 3: Multi-Robot Swarm

**Dedicated Router Host:**

```bash
docker run -d --name zenoh-router --network host robotics/zenoh-router:latest
```

**Each Robot/Service:**

```
ZENOH_ROUTER=tcp/192.168.1.1:7447  # Router host IP
```

## Time Synchronization

For accurate sensor fusion across robots, synchronize clocks using PTP:

**Master (typically server):**

```bash
sudo PTP_ROLE=master ./scripts/sync-time.sh
```

**Slaves (robots):**

```bash
sudo PTP_MASTER=192.168.1.100 ./scripts/sync-time.sh
```

## Building Images

### Option 1: Build Locally

```bash
# Build all services
./scripts/build-all.sh

# Or build individually
cd services/dispatch && docker build -t robotics/dispatch:latest .
```

### Option 2: Multi-Arch for ARM64 (Jetson)

```bash
# Enable buildx
docker buildx create --name multiarch --use

# Build for both x86 and ARM64
PLATFORMS="linux/amd64,linux/arm64" ./scripts/build-all.sh

# Or push to registry
PUSH=true ./scripts/build-all.sh
```

## Configuration Management

### Environment Variables

Each host needs a `.env` file:

```bash
# Required
HOST_ID=unique-host-id       # e.g., jetson-01, server-01
HOST_ROLE=robot|cluster|dev  # Informational only
ZENOH_ROUTER=tcp/host:7447   # Or 'auto' for multicast discovery

# Data paths
DATA_PATH=/data
MCAP_PATH=/data/mcap
USD_PATH=/data/usd
MODEL_PATH=/data/models
```

### Service Configuration

Override service configs by mounting custom YAML:

```bash
docker run \
  -v ./my-dispatch-config.yaml:/app/config/default.yaml \
  robotics/dispatch:latest
```

Or edit `services/<service>/config/default.yaml` before building.

## Network Configuration

### Ports

- **7447** (TCP/UDP): Zenoh router
- **7446** (UDP): Zenoh multicast discovery
- **5000**: Dispatch API
- **8080**: Visualization web UI

### Firewall Rules

```bash
# Allow Zenoh traffic
sudo ufw allow 7447/tcp
sudo ufw allow 7447/udp
sudo ufw allow 7446/udp

# Allow API access
sudo ufw allow 5000/tcp
sudo ufw allow 8080/tcp
```

## Health Monitoring

### Manual Checks

```bash
# Check service status
docker-compose ps

# Check logs
docker-compose logs -f dispatch

# Health check script
./scripts/health-check.sh
```

### Automated Monitoring

Set up systemd service to restart on failure:

```ini
# /etc/systemd/system/robotics.service
[Unit]
Description=Robotics Platform
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/user/robotics
ExecStart=/usr/bin/docker-compose up -d
ExecStop=/usr/bin/docker-compose down

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable robotics
sudo systemctl start robotics
```

## Data Management

### Log Backup

Regularly back up MCAP logs:

```bash
# Set backup destination
export BACKUP_DEST=s3://my-bucket/logs

# Run backup
./scripts/backup-logs.sh
```

### Data Volumes

Docker volumes persist data:

```bash
# List volumes
docker volume ls

# Backup volume
docker run --rm -v twin-data:/data -v $(pwd):/backup \
  ubuntu tar czf /backup/twin-backup.tar.gz /data
```

## Troubleshooting

### Can't Connect to Zenoh Router

```bash
# Check router status
docker logs zenoh-router

# Test connection
nc -zv <router-ip> 7447

# Try multicast discovery
ZENOH_ROUTER=auto docker-compose up dispatch
```

### Dispatch Can't Find Robots

```bash
# Check robot capability registration
curl http://localhost:5000/api/v1/robots

# If empty, check robot logs in target repo
# Robot should publish to /capabilities/robot/<robot_id>
```

### Time Sync Issues

```bash
# Check PTP status
sudo ptp4l -i eth0 -m

# Check clock offset
chronyc sources
```

## Next Steps

- [Building Robots](building_robots.md) - Create a target repo
- [Mission Examples](mission_examples.md) - Try sample missions
- [Architecture Overview](architecture.md) - Understand the system
