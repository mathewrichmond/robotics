# Jetson Target Repo Integration

This document describes the integration between the `jetson-orin-nano` target repository and the cross-platform `robotics` system.

## Integration Overview

The Jetson robot has been integrated into the platform through a bridge architecture that maintains the existing ROS 2 implementation while enabling cross-platform communication via Zenoh.

### Key Design Decisions

1. **Hybrid ROS 2 + Zenoh**: Keep ROS 2 nodes running, bridge topics to Zenoh
2. **Adapter Pattern**: Create adapters that wrap ROS 2 nodes and implement platform interfaces
3. **Selective Bridging**: Only bridge topics needed by platform (not full ROS 2 graph)
4. **PTP Time Sync**: Microsecond-level synchronization for sensor fusion

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Jetson Robot                            │
│                                                                 │
│  ┌──────────────────┐           ┌──────────────────────────┐   │
│  │  ROS 2 Graph     │           │  Platform Bridge         │   │
│  │                  │           │                          │   │
│  │  • nvblox        │──────────▶│  JetsonPerception        │───┼──▶ Zenoh
│  │  • RealSense     │  Topics   │  - TSDF serialization    │   │    Digital Twin
│  │  • Visual SLAM   │           │  - Pose publishing       │   │
│  │  • Audio         │           │  - Image forwarding      │   │
│  │                  │           │                          │   │
│  │  • VLA Planner   │◀──────────│  JetsonControl           │◀──┼─── Zenoh
│  │  • Pan/Tilt      │  Topics   │  - Mission translation   │   │    Dispatch
│  │  • Base          │           │  - Status reporting      │   │
│  │                  │           │                          │   │
│  │  • Health        │           │  JetsonRobot (Main)      │   │
│  │  • Power         │           │  - Capability reg        │   │
│  │  • Monitoring    │           │  - Lifecycle mgmt        │   │
│  └──────────────────┘           └──────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                            │
                            │ Zenoh
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Platform Services (Server)                   │
│                                                                 │
│  • Dispatch  → Routes missions based on capabilities           │
│  • Twin      → Merges TSDF maps from robots                    │
│  • Training  → VLA training on MCAP logs                       │
│  • Planning  → Fleet-level path planning                       │
│  • Logging   → MCAP recording with active learning triggers    │
│  • Viz       → Foxglove Studio integration                     │
└─────────────────────────────────────────────────────────────────┘
```

## Interface Definitions

### 1. Perception Data Interfaces

Defined in [`interfaces/sensor_data/msg/`](../interfaces/sensor_data/msg/):

**TSDFUpdate.msg** ([spec](../interfaces/sensor_data/msg/TSDFUpdate.msg))
- Incremental TSDF voxel block updates from nvblox
- Supports compression (zstd/lz4)
- Includes PTP timestamps for synchronization
- Voxel block structure: indices + serialized distance/weight data

**ESDF.msg** ([spec](../interfaces/sensor_data/msg/ESDF.msg))
- Euclidean Signed Distance Field for planning
- Region of interest (ROI) specification
- Optional gradient vectors for trajectory optimization
- Binary obstacles layer for collision checking

**RobotPose.msg** ([spec](../interfaces/sensor_data/msg/RobotPose.msg))
- Global frame pose with 6x6 covariance matrix
- Pose source type (visual_slam, icp, fusion, etc.)
- Confidence and tracking quality metrics
- Factor graph integration metadata (keyframes, loop closures)

**CameraArray.msg** ([spec](../interfaces/sensor_data/msg/CameraArray.msg))
- Multi-camera system descriptor
- Pan/tilt articulation state and limits
- Intrinsics and extrinsics
- Hardware synchronization status

### 2. Mission Control Interfaces

Defined in [`interfaces/missions/msg/`](../interfaces/missions/msg/):

**Mission.msg** ([spec](../interfaces/missions/msg/Mission.msg))
- Natural language command
- Required capabilities
- Priority and timeout
- Additional parameters (JSON)

**MissionStatus.msg** / **MissionResult.msg**
- Status: pending, in_progress, completed, failed, cancelled
- Progress updates
- Final result with outcome details

### 3. Subsystem Command Interfaces

Defined in [`interfaces/subsystems/msg/`](../interfaces/subsystems/msg/):

**PanTiltGoal.msg** - Camera articulation commands
**BaseVelocity.msg** - Mobile base velocity commands
**GripperCommand.msg** - Gripper control (future)

## Time Synchronization (PTP)

All time-sensitive interfaces include PTP timestamp fields:

```yaml
timestamp: float64          # Seconds since epoch (PTP)
timestamp_ns: int64         # Nanoseconds since epoch
clock_source: string        # "ptp", "system", or "mock"
ptp_synced: bool           # True if using PTP clock
```

### PTP Setup

Enhanced [`common/robotics_common/time_sync.py`](../common/robotics_common/time_sync.py) with:
- PTP clock source support via `/dev/ptp0`
- Timestamp validation (age check, future tolerance)
- Sync quality validation (multi-camera frame sync)
- Helper functions: `create_timestamp_dict()`, `validate_timestamp_dict()`

Target repo PTP configuration:
```bash
# Jetson: Install and configure linuxptp
sudo apt install linuxptp
sudo systemctl enable ptp4l
sudo systemctl start ptp4l

# Server: Configure as PTP master
# Verify sync: offset_from_master < 100μs
```

## Zenoh Communication Layer

### ROS 2 Bridge Helpers

Added to [`common/robotics_common/zenoh_bridge.py`](../common/robotics_common/zenoh_bridge.py):

- `serialize_ros2_message()` - ROS 2 CDR serialization
- `deserialize_ros2_message()` - ROS 2 CDR deserialization
- `ROS2ZenohBridge` class:
  - `bridge_ros2_to_zenoh()` - Forward ROS 2 topic to Zenoh
  - `bridge_zenoh_to_ros2()` - Forward Zenoh key to ROS 2 topic
  - `bridge_bidirectional()` - Two-way bridging
- `load_bridge_config()` - Load YAML bridge configuration

### Topic Mapping

Defined in [`jetson-orin-nano/src/platform_bridge/config/bridge_config.yaml`](../../jetson-orin-nano/src/platform_bridge/config/bridge_config.yaml):

Key mappings:
```yaml
# Perception outputs
/hardware/camera_front/color/image_raw → /robot/jetson-01/sensors/camera/left/image
/hardware/camera_front/aligned_depth_to_color/image_raw → /robot/jetson-01/sensors/depth/left/depth
/vision/global_pose → /robot/jetson-01/perception/pose

# Mission control
/robot/jetson-01/mission/command → /vla/command (via adapter)
/vla/execution_feedback → /robot/jetson-01/mission/status (via adapter)

# Subsystems
/robot/jetson-01/subsystem/base/velocity → /control/cmd_vel
```

## Platform Bridge Implementation

Located in [`jetson-orin-nano/src/platform_bridge/`](../../jetson-orin-nano/src/platform_bridge/):

### 1. JetsonPerception (`jetson_perception.py`)

Extends `robotics_sdk.PerceptionBase`:

```python
class JetsonPerception(PerceptionBase):
    def __init__(self, robot_id, ros2_node, zenoh_bridge):
        # Subscribe to ROS 2 topics
        # - /vision/global_pose → publish_pose()
        # - /hardware/camera_*/color/image_raw → publish_image()
        # - /nvblox/status → trigger TSDF extraction
        
    def _pose_callback(self, msg):
        # Convert ROS 2 PoseWithCovariance to RobotPose
        # Add PTP timestamp
        # Publish to /robot/{robot_id}/perception/pose
```

### 2. JetsonControl (`jetson_control.py`)

Extends `robotics_sdk.ControlBase`:

```python
class JetsonControl(ControlBase):
    def __init__(self, robot_id, ros2_node, zenoh_bridge):
        # Subscribe to platform mission commands
        self.subscribe_missions(self.on_mission)
        
    def on_mission(self, mission):
        # Forward command to VLA controller
        # Monitor VLA execution feedback
        # Report status back to platform
```

### 3. JetsonRobot (`jetson_robot.py`)

Main entry point:

```python
class JetsonRobot(RobotBase):
    def __init__(self, robot_id, config_path, zenoh_router):
        # Load capability configuration
        # Initialize Zenoh session
        # Create perception and control adapters
        
    def start(self):
        # Start adapters
        # Register capabilities with platform
        
    def spin(self):
        # Spin ROS 2 node
```

## Capability Registration

Defined in [`jetson-orin-nano/src/platform_bridge/config/capability.yaml`](../../jetson-orin-nano/src/platform_bridge/config/capability.yaml):

```yaml
robot_id: "jetson-01"
robot_type: "pantilt_stereo_mobile"

capabilities:
  - vision_3d
  - pan_tilt_cameras
  - stereo_vision
  - indoor_navigation
  - object_detection
  - screen_detection
  - text_recognition
  - spatial_mapping
  - pose_estimation

sensors:
  cameras:
    - name: "left"
      type: "realsense_d435i"
      pan_range: [-90, 90]
      tilt_range: [-45, 45]
  # ...

actuators:
  pan_tilt:
    - name: "left_pantilt"
      type: "dynamixel_ax12"
  base:
    type: "differential_drive"
    max_velocity: 0.5  # m/s
```

Published to `/capabilities/robot/jetson-01` on startup.

## VLA Controller Integration

Updated [`jetson-orin-nano/src/modules/vla_planner/vla_planner/vla_controller_node.py`](../../jetson-orin-nano/src/modules/vla_planner/vla_planner/vla_controller_node.py):

Added mission command support:
```python
# New subscription
self.command_sub = self.create_subscription(
    String, "/vla/command", self._command_callback, 10
)

def _command_callback(self, msg):
    command = msg.data
    # Process natural language command
    # Generate action sequence
    # Publish execution feedback
```

## Digital Twin Integration

Updated [`services/twin/src/map_merger.py`](../services/twin/src/map_merger.py):

Added nvblox TSDF support:
```python
def _merge_robot_tsdf(self, robot_id, tsdf_data):
    # Deserialize voxel blocks
    # Decompress (zstd/lz4) if needed
    # Transform to global frame using robot pose
    # Merge voxels using weighted average
    # Update global map bounds
```

Features:
- Voxel block-based incremental merging
- Weighted average for overlapping observations
- Transform from robot frame to global frame
- Compression support (zstd, lz4)

## Testing Strategy

### 1. Unit Tests

- Time synchronization validation
- Message serialization/deserialization
- TSDF voxel block parsing
- Pose transformation

### 2. Integration Tests

**Capability Discovery**:
```bash
# Server
zenoh-cli sub "/capabilities/robot/*"

# Jetson
python3 -m platform_bridge.jetson_robot
```

**Mission Execution**:
```python
# Send test mission
mission = {
    "mission_id": "test-001",
    "command": "Look at the door",
    ...
}
session.put("/robot/jetson-01/mission/command", ...)

# Monitor status
session.declare_subscriber("/robot/jetson-01/mission/status", ...)
```

**TSDF Streaming**:
```bash
# Monitor TSDF updates
zenoh-cli sub "/robot/jetson-01/perception/tsdf"
```

### 3. Time Sync Validation

- Verify PTP offset < 100μs between Jetson and Server
- Test multi-camera frame synchronization
- Validate TSDF merge with time-aligned frames
- Monitor for timestamp drift over 1-hour operation

### 4. Factor Graph Integration

- Move robot, collect visual features
- Verify loop closure detection
- Check pose corrections propagate back to Jetson
- Validate "state lock" maintains camera alignment

## Deployment

### Development Setup

```bash
# 1. Install platform SDK on Jetson
cd /path/to/robotics
pip install -e common/robotics_common
pip install -e common/robotics_sdk

# 2. Install platform bridge
cd /path/to/jetson-orin-nano/src/platform_bridge
pip install -e .

# 3. Configure PTP
sudo apt install linuxptp
# Edit /etc/linuxptp/ptp4l.conf
sudo systemctl start ptp4l

# 4. Run
export HOST_ID=jetson-01
export ZENOH_ROUTER=tcp/192.168.1.100:7447
python3 -m platform_bridge.jetson_robot
```

### Production Setup

```bash
# 1. Create systemd service
sudo cp config/systemd/platform_bridge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable platform_bridge.service
sudo systemctl start platform_bridge.service

# 2. Verify
systemctl status platform_bridge.service
journalctl -u platform_bridge.service -f
```

## Future Enhancements

### Short Term

1. **Complete TSDF Extraction**: Implement proper nvblox TSDF layer subscription
2. **ESDF Publishing**: Extract and publish ESDF for planning
3. **Ray-casting Service**: Generate synthetic VLA inputs from TSDF
4. **Active Learning Triggers**: Detect high-uncertainty scenarios

### Medium Term

1. **Pure Python Migration**: Eliminate ROS 2 dependency for core perception
2. **Hardware Abstraction**: Reusable RealSense/nvblox wrappers
3. **Multi-Robot Testing**: Test with 2+ Jetson robots
4. **Loop Closure Integration**: Full factor graph support

### Long Term

1. **Distributed VLA Training**: On-robot learning
2. **Sim-to-Real Pipeline**: Automated synthetic data generation
3. **Fleet Management**: Multi-robot coordination algorithms
4. **Performance Optimization**: GPU-accelerated map merging

## References

- [Platform Architecture](ARCHITECTURE.md)
- [Building Robots Guide](BUILDING_ROBOTS.md)
- [Integration Plan](~/.cursor/plans/jetson_platform_integration_*.plan.md)
- [Capability Schema](../interfaces/capabilities/schema.yaml)
- [Jetson Platform Bridge](../../jetson-orin-nano/src/platform_bridge/README.md)
