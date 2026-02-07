# Robotics Interfaces

This package contains auto-generated Python code from the interface definitions.

## Code Generation

Interfaces are defined in the `interfaces/` directory at the repository root:

- `interfaces/sensor_data/msg/` - ROS2 message definitions
- `interfaces/missions/msg/` - Mission interface messages
- `interfaces/subsystems/msg/` - Subsystem control messages
- `interfaces/*/schema.proto` - Protobuf schemas

### Generating Python Code

```bash
# Generate ROS2 Python interfaces
colcon build --packages-select robotics_interfaces

# Generate Protobuf Python code
protoc --python_out=. interfaces/**/schema.proto
```

## Usage

```python
from robotics_interfaces.sensor_data import TSDFUpdate, RobotPose
from robotics_interfaces.missions import Mission, MissionStatus
from robotics_interfaces.subsystems import PanTiltGoal, BaseVelocity

# Use generated message types
mission = Mission(
    mission_id="m-001",
    command="Check if TV is on",
    required_capabilities=["vision_3d"],
    priority=1
)
```

## Note

This package is populated during the build process. Interface definitions
are maintained in `../../interfaces/`.
