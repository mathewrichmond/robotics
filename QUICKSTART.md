# Quick Start Guide

Get up and running with the robotics platform in minutes.

## Prerequisites

- Docker 20.10+ with Buildx
- Docker Compose V2
- Python 3.10+

## Option 1: Development (Single Machine)

Perfect for testing and development:

```bash
# 1. Clone the repository
git clone https://github.com/user/robotics.git
cd robotics

# 2. Configure environment
cp .env.example .env
# Edit .env: set HOST_ID=dev-laptop, ZENOH_ROUTER=auto

# 3. Install Python packages (optional, for local development)
pip install -e .

# 4. Start all services
./scripts/deploy-local.sh

# 5. Verify health
./scripts/health-check.sh
```

Access:
- **Dispatch API**: http://localhost:5000
- **Visualization**: http://localhost:8080
- **Zenoh Router**: tcp://localhost:7447

## Option 2: Robot + Server (Production)

Distributed deployment for real robots:

### On Server

```bash
cd robotics

# 1. Configure as cluster node
cp config/example-server.env .env
# Edit: HOST_ID=server-01, ZENOH_ROUTER=tcp/0.0.0.0:7447

# 2. Start platform services
docker-compose up -d zenoh-router dispatch twin training logging visualization

# 3. Note your server IP
hostname -I
# Example output: 192.168.1.100
```

### On Robot (Target Repo)

```bash
# 1. Create target repo (see docs/BUILDING_ROBOTS.md)
mkdir jetson-orin-nano && cd jetson-orin-nano

# 2. Configure to connect to server
cp ../robotics/config/example-robot.env .env
# Edit: HOST_ID=jetson-01, ZENOH_ROUTER=tcp/192.168.1.100:7447

# 3. Implement perception and control (see docs)
# ... (follow BUILDING_ROBOTS.md guide)

# 4. Start robot services
docker-compose up -d
```

## Verify System

### Check Robot Registration

```bash
# From any machine (adjust server IP)
curl http://192.168.1.100:5000/api/v1/robots

# Expected output:
# {
#   "robots": [
#     {
#       "robot_id": "jetson-01",
#       "capabilities": ["pan_tilt_camera", "stereo_vision"],
#       "last_seen": "2024-01-15T10:30:00Z"
#     }
#   ]
# }
```

### Submit Test Mission

```bash
curl -X POST http://192.168.1.100:5000/api/v1/missions \
  -H "Content-Type: application/json" \
  -d '{
    "command": "Look around the room",
    "required_capabilities": ["pan_tilt_camera"],
    "priority": 3
  }'

# Expected output:
# {
#   "mission_id": "m-abc123",
#   "robot_id": "jetson-01",
#   "status": "submitted"
# }
```

### Monitor Mission

```bash
# Check mission status
curl http://192.168.1.100:5000/api/v1/missions/m-abc123

# Watch robot logs (on robot host)
docker-compose logs -f control
```

## Common Commands

### Service Management

```bash
# Start specific services
docker-compose up -d dispatch twin

# Stop all services
docker-compose down

# Restart a service
docker-compose restart dispatch

# View logs
docker-compose logs -f dispatch
```

### Health Monitoring

```bash
# Run health check
./scripts/health-check.sh

# Check service status
docker-compose ps

# View Zenoh router logs
docker logs zenoh-router
```

### Build Images

```bash
# Build all services
./scripts/build-all.sh

# Build single service
cd services/dispatch
docker build -t robotics/dispatch:latest .
```

### Remote Deployment

```bash
# Deploy to robot
./scripts/deploy-remote.sh jetson-01.local

# Deploy specific services to server
./scripts/deploy-remote.sh server-01 dispatch twin
```

## Troubleshooting

### Can't Connect to Zenoh Router

```bash
# Check if router is running
docker ps | grep zenoh-router

# Check network connectivity
nc -zv <router-ip> 7447

# Try multicast discovery instead
# In .env: ZENOH_ROUTER=auto
```

### Robot Not Registering

```bash
# Check robot logs
docker-compose logs control perception

# Verify robot is publishing capabilities
# Should see log: "Registered capabilities: [...]"

# Check network connectivity to router
ping <router-ip>
```

### Dispatch Can't Find Robots

```bash
# List registered robots
curl http://localhost:5000/api/v1/robots

# If empty, check:
# 1. Robot is running and connected
# 2. Robot called register_capabilities()
# 3. Zenoh router is reachable from robot
```

## Next Steps

1. **Build a Robot**: Follow [docs/BUILDING_ROBOTS.md](docs/BUILDING_ROBOTS.md)
2. **Learn Architecture**: Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
3. **Deploy Production**: See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
4. **Explore Interfaces**: Check [interfaces/*/README.md](interfaces/)

## Getting Help

- Documentation: `docs/`
- Service READMEs: `services/*/README.md`
- Interface specs: `interfaces/*/README.md`
- Example configurations: `config/`

## Development Tips

### Local Development with Hot Reload

```bash
# Use dev compose for live code updates
docker-compose -f docker-compose.yaml -f docker-compose.dev.yaml up
```

### Testing Capability Flow

```bash
# Run automated test
./scripts/test-capability-flow.sh
```

### Time Synchronization (Multi-Robot)

```bash
# On master (usually server)
sudo PTP_ROLE=master ./scripts/sync-time.sh

# On slaves (robots)
sudo PTP_MASTER=192.168.1.100 ./scripts/sync-time.sh
```

### Backup Logs

```bash
# Configure backup destination
export BACKUP_DEST=s3://my-bucket/logs

# Run backup
./scripts/backup-logs.sh
```

Happy building! 🤖
