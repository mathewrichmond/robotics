# Zenoh Communication Layer

Zenoh provides the core pub/sub and query/reply infrastructure for the robotics platform.

## Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Robots    │─────▶│ Zenoh Router │◀─────│  Services   │
│ (peer mode) │      │ (central hub)│      │ (peer mode) │
└─────────────┘      └──────────────┘      └─────────────┘
```

## Deployment

### Option 1: Docker (Recommended)
```bash
cd zenoh
docker build -t robotics/zenoh-router:latest .
docker run -d \
  --name zenoh-router \
  --network host \
  -v $(pwd)/router.yaml:/etc/zenoh/router.yaml \
  robotics/zenoh-router:latest
```

### Option 2: Direct Installation
```bash
cargo install zenohd --version 0.10.1-rc
zenohd -c router.yaml
```

## Configuration

Edit `router.yaml` to:
- Change listen ports (default: 7447)
- Enable storage for specific topics
- Configure access control
- Connect to remote routers

## Client Configuration

Services and robots connect as peers:

```python
from robotics_common import create_zenoh_session

# Auto-discover router via multicast
session = create_zenoh_session(mode="peer")

# Or specify router explicitly
session = create_zenoh_session(
    mode="peer",
    router="tcp/192.168.1.100:7447"
)
```

## ROS2 Bridge (for target repos)

Target repos needing ROS2 compatibility should run the `ros2-zenoh-bridge` as a sidecar:

```bash
# In jetson-orin-nano repo (example)
docker run -d \
  --name ros2-zenoh-bridge \
  --network host \
  eclipse/zenoh-bridge-dds:latest \
  --allow /robot/jetson-01/**
```

This bridges ROS2 DDS topics to Zenoh for cross-platform communication.

## Topic Hierarchy

See `interfaces/` for standardized topic structure:
- `/robot/<robot_id>/sensors/**` - Sensor data
- `/robot/<robot_id>/perception/**` - Perception outputs
- `/robot/<robot_id>/mission/**` - Mission commands/status
- `/capabilities/robot/<robot_id>` - Capability registration
- `/twin/**` - Digital twin state
- `/logging/events` - Active learning events

## Monitoring

Check router status:
```bash
docker logs zenoh-router
```

Query active sessions:
```bash
# Install zenoh CLI tools
cargo install zenoh --features zenoh/transport_tcp

# List peers
z_scout
```
