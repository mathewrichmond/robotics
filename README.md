# Robotics - Cross-Platform Framework

A distributed robotics framework for building intelligent robot swarms with a shared digital twin.

## Architecture

This repository contains the **cross-platform framework**:
- Platform-agnostic services (dispatch, twin, training, simulation, planning, logging, visualization)
- Standardized interfaces that robots must implement
- Robot SDK for building target implementations
- Deployment tools for multi-repo orchestration

Robot-specific implementations live in **target repositories** (e.g., `jetson-orin-nano`).

## Key Concepts

### Hierarchical Control
```
System Level: "Check if TV is on" → Dispatch Service
     ↓
Robot Level: VLA translates to subsystem commands
     ↓
Subsystem Level: position_cameras(pan=30°, tilt=10°)
     ↓
Hardware Level: Servo driver executes
```

### Capability-Based Routing

Robots register capabilities on startup. Dispatch routes missions to capable robots automatically.

```yaml
# Robot registers capabilities
capabilities:
  - vision_3d
  - pan_tilt_cameras
  - screen_detection
```

### Multi-Repo Architecture

- **This repo (`robotics`)**: Services, interfaces, SDK, deployment tools
- **Target repos** (e.g., `jetson-orin-nano`): Hardware-specific perception, control, drivers

## Quick Start

### 1. Install Dependencies

```bash
pip install -e .
```

### 2. Deploy Services Locally

```bash
# Start core platform services
./scripts/deploy-local.sh

# Or manually with docker-compose
docker-compose up -d
```

### 3. Health Check

```bash
./scripts/health-check.sh
```

### 4. Deploy to Remote Hosts

```bash
# Deploy to robot
./scripts/deploy-remote.sh jetson-01.local

# Deploy specific services to server
./scripts/deploy-remote.sh server-01 dispatch twin training
```

## Directory Structure

```
robotics/
├── services/          # Platform-agnostic services
│   ├── dispatch/      # Mission dispatcher
│   ├── twin/          # Digital twin
│   ├── training/      # VLA training
│   ├── planning/      # Fleet planning
│   ├── simulation/    # Isaac Sim integration
│   ├── logging/       # MCAP logging
│   └── visualization/ # Web dashboard
├── interfaces/        # Standardized interfaces
│   ├── sensor_data/   # Sensor/perception interfaces
│   ├── missions/      # Mission interfaces
│   ├── subsystems/    # Subsystem control
│   └── capabilities/  # Capability registration
├── common/            # Shared Python packages
│   ├── robotics_common/     # Core utilities (transforms, time, zenoh)
│   ├── robotics_sdk/        # SDK for building robots
│   └── robotics_interfaces/ # Generated interface code
├── zenoh/             # Zenoh router configuration
├── scripts/           # Deployment automation
├── config/            # Configuration examples
├── docs/              # Documentation
├── docker-compose.yaml     # Service orchestration
└── pyproject.toml          # Python project config
```

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Interface Specifications](docs/interfaces.md)
- [Building Robots](docs/building_robots.md) - How to create target repos
- [Deployment Guide](docs/deployment.md)
- [Mission Examples](docs/mission_examples.md)

## Services

### Dispatch
System-level mission dispatcher with capability-based routing.

### Twin
Multi-robot digital twin with OpenUSD and GTSAM state estimation.

### Training
VLA training pipeline with active learning and synthetic data generation.

### Planning
Fleet-level path planning and multi-robot coordination.

### Simulation
Isaac Sim integration for testing and synthetic data generation.

### Logging
MCAP-based logging with active learning event detection.

### Visualization
Foxglove Studio integration for fleet monitoring.

## Development

### Running Tests

```bash
# All tests
pytest

# Integration tests
pytest tests/integration/

# Specific service
pytest services/dispatch/tests/
```

### Building Docker Images

```bash
# Build all services (multi-arch)
./scripts/build-all.sh

# Build single service
cd services/dispatch
docker build -t robotics/dispatch:latest .
```

## Contributing

1. Services should be platform-agnostic (multi-arch Docker images)
2. All communication via standardized interfaces in `interfaces/`
3. Follow the Robot SDK patterns for consistency
4. Add integration tests for cross-service communication

## License

MIT
