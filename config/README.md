# Configuration Management

This directory contains example configurations for different deployment scenarios.

## Environment Variables

Copy `.env.example` to `.env` and customize for your host:

```bash
cp .env.example .env
```

### Required Variables

- `HOST_ID`: Unique identifier for this host (e.g., `jetson-01`, `server-01`)
- `HOST_ROLE`: Role hint (e.g., `robot`, `cluster`, `dev`) - informational only
- `ZENOH_ROUTER`: Zenoh router address (use `auto` for multicast discovery)

### Data Paths

- `DATA_PATH`: Base path for persistent data (default: `./data`)
- `MCAP_PATH`: MCAP log storage (default: `${DATA_PATH}/mcap`)
- `USD_PATH`: OpenUSD stage storage (default: `${DATA_PATH}/usd`)
- `MODEL_PATH`: Model checkpoint storage (default: `${DATA_PATH}/models`)

## Service Configurations

Each service has a `config/default.yaml` that can be overridden:

```bash
# Mount custom config
docker run -v ./my-config.yaml:/app/config/default.yaml robotics/dispatch
```

## Deployment Scenarios

### Scenario 1: Single Development Machine

All services on one host with auto-discovery:

```bash
# .env
HOST_ID=dev-laptop
HOST_ROLE=dev
ZENOH_ROUTER=auto
```

```bash
docker-compose up
```

### Scenario 2: Robot + Server

Robot runs perception/control (in target repo), server runs platform services:

**Server `.env`:**
```
HOST_ID=server-01
HOST_ROLE=cluster
ZENOH_ROUTER=tcp/0.0.0.0:7447
```

**Robot `.env` (in jetson-orin-nano repo):**
```
HOST_ID=jetson-01
HOST_ROLE=robot
ZENOH_ROUTER=tcp/192.168.1.100:7447  # Server IP
```

### Scenario 3: Multi-Robot Swarm

Router on dedicated host, robots and services distributed:

**Router host:**
```bash
docker run -d --network host robotics/zenoh-router
```

**Each robot/service:**
```
ZENOH_ROUTER=tcp/192.168.1.1:7447  # Router IP
```

## Per-Robot Configuration

Target repos (e.g., `jetson-orin-nano`) should include:

```yaml
# robot_config.yaml
robot_id: jetson-01
capabilities:
  - pan_tilt_camera
  - stereo_vision
  - mobile_base

sensors:
  camera_left:
    type: realsense_d435
    frame_id: camera_left_link
  camera_right:
    type: realsense_d435
    frame_id: camera_right_link

actuators:
  pan_tilt:
    type: dynamixel
    pan_joint: pan_joint
    tilt_joint: tilt_joint
```

This config is read by the robot's implementation of `RobotBase` from `robotics_sdk`.
