# Architecture Overview

## Design Philosophy

The robotics platform is built on three core principles:

1. **Swarm-as-Cluster**: Robots are compute nodes that can run any service, not just perception/control
2. **Interface-First**: All communication through standardized contracts in `interfaces/`
3. **Multi-Repo**: Cross-platform framework (this repo) + hardware-specific targets (separate repos)

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Zenoh Communication Layer                │
│              (Pub/Sub, Query/Reply, Discovery)               │
└─────────────────────────────────────────────────────────────┘
           ↑              ↑              ↑              ↑
           │              │              │              │
    ┌──────┴──────┐ ┌────┴─────┐ ┌──────┴──────┐ ┌────┴─────┐
    │   Robot 1   │ │ Robot 2  │ │  Services   │ │   Dev    │
    │ (Jetson)    │ │ (Sim)    │ │  (Server)   │ │ (Laptop) │
    └─────────────┘ └──────────┘ └─────────────┘ └──────────┘
         │               │             │               │
    Perception      Perception    Dispatch         Foxglove
    Control         Control       Twin             Studio
    (hardware)      (virtual)     Training
                                  Planning
                                  Logging
                                  Viz
```

## Hierarchical Control

```
┌─────────────────────────────────────────────────────────────┐
│ System Level: Natural Language Mission                      │
│ "Check if the TV is on"                                     │
└──────────────────────┬──────────────────────────────────────┘
                       │
            ┌──────────▼──────────┐
            │  Dispatch Service   │
            │ (Capability Match)  │
            └──────────┬──────────┘
                       │
            Mission → Robot with 'screen_detection' capability
                       │
┌──────────────────────▼──────────────────────────────────────┐
│ Robot Level: VLA (Vision-Language-Action)                   │
│ - Parse mission                                             │
│ - Query digital twin for context                            │
│ - Generate subsystem commands                               │
└──────────────────────┬──────────────────────────────────────┘
                       │
            ┌──────────┴──────────┐
            │   Subsystem Level   │
            │ - position_cameras(pan=30°, tilt=10°)           │
            │ - capture_rgb()                                 │
            │ - detect_screen()                               │
            └──────────┬──────────┘
                       │
┌──────────────────────▼──────────────────────────────────────┐
│ Hardware Level: Drivers                                     │
│ - Dynamixel servo control                                   │
│ - RealSense SDK                                             │
│ - Screen detection model                                    │
└─────────────────────────────────────────────────────────────┘
```

## Component Roles

### Cross-Platform Services (this repo)

**Dispatch Service**
- Routes missions to capable robots
- Maintains robot capability registry
- Tracks mission lifecycle
- REST API for external control

**Digital Twin Service**
- Merges TSDF maps from all robots
- Maintains global state using GTSAM factor graphs
- Publishes unified world representation (OpenUSD)
- Handles loop closure detection

**Training Service**
- Trains VLA models on MCAP logs
- Generates synthetic data from TSDF (ray-casting)
- Monitors for novel/high-entropy scenarios
- Manages model checkpoints and deployment

**Planning Service**
- Fleet-level path planning
- Multi-robot coordination
- Uses global ESDF from digital twin

**Simulation Service**
- Acts as virtual robot for testing
- Isaac Sim integration
- Generates synthetic sensor data

**Logging Service**
- Records all robot data to MCAP
- Detects events for active learning
- Manages log upload to cloud storage

**Visualization Service**
- Web dashboard for fleet status
- Foxglove Studio bridge
- Mission monitoring

### Target Repo Responsibilities

Target repos (e.g., `jetson-orin-nano`) implement:

**Perception**
- Camera drivers (RealSense, etc.)
- nvblox TSDF/ESDF generation
- Pose estimation
- Publishes to standardized topics

**Control**
- VLA inference (subscribes to missions)
- Subsystem command generation
- Safety checks using ESDF
- Publishes status/results

**Hardware Drivers**
- Actuator control (servo, motors)
- Low-level hardware interfaces

## Communication Patterns

### Topic Hierarchy

```
/robot/<robot_id>/
├── sensors/
│   ├── camera_left/rgb
│   ├── camera_left/depth
│   └── imu
├── perception/
│   ├── tsdf          # Incremental TSDF updates
│   ├── esdf          # Local ESDF for planning
│   └── pose          # Pose estimate
├── mission/
│   ├── command       # From dispatch
│   ├── status        # To dispatch
│   └── result        # Final outcome
└── subsystem/
    ├── pan_tilt/goal
    ├── base/velocity
    └── gripper/command

/capabilities/robot/<robot_id>  # Capability registration

/twin/
├── global_map       # Merged TSDF/ESDF
└── robot_poses      # All robot poses

/logging/events      # Active learning triggers
```

### Data Flow Example: Mission Execution

1. **User submits mission** via Dispatch API:
   ```json
   {
     "command": "Check if TV is on",
     "required_capabilities": ["pan_tilt_camera", "screen_detection"]
   }
   ```

2. **Dispatch finds capable robot**:
   - Queries `/capabilities/robot/*`
   - Selects best match (e.g., `jetson-01`)

3. **Mission sent to robot**:
   - Published to `/robot/jetson-01/mission/command`

4. **Robot VLA processes**:
   - Queries `/twin/global_map` for context
   - Generates subsystem commands
   - Publishes to `/robot/jetson-01/subsystem/pan_tilt/goal`

5. **Perception provides feedback**:
   - Publishes updates to `/robot/jetson-01/sensors/camera_left/rgb`
   - VLA adjusts camera pose as needed

6. **Robot reports result**:
   - Published to `/robot/jetson-01/mission/result`
   - Dispatch updates mission status

7. **Logging captures event**:
   - All data recorded to MCAP
   - If novel/uncertain, triggers active learning

## State Estimation

### Factor Graph (GTSAM)

The digital twin uses factor graphs to maintain "state lock":

```
Nodes: Robot poses, landmark positions
Edges: Odometry, loop closures, landmark observations

Prior ──┐
        │
   ┌────▼────┐   Odom   ┌─────────┐   Odom   ┌─────────┐
   │ Pose 0  ├─────────▶│ Pose 1  ├─────────▶│ Pose 2  │
   └─────────┘          └────┬────┘          └────┬────┘
                             │                     │
                        Landmark                   │
                        Observation          Loop Closure
                             │                     │
                        ┌────▼────┐                │
                        │Landmark │◀───────────────┘
                        └─────────┘
```

**Benefits:**
- Drift correction via loop closure
- Multi-sensor fusion (visual, IMU, odometry)
- Maintains consistent camera frame alignment

## Multi-Repo Integration

### Framework Repo (this: `robotics`)

Provides:
- `robotics_sdk`: Base classes (`RobotBase`, `PerceptionBase`, `ControlBase`)
- `robotics_common`: Utilities (transforms, time sync, Zenoh wrapper)
- Standardized interfaces (ROS2 messages, schemas)

### Target Repo (e.g., `jetson-orin-nano`)

Implements:

```python
from robotics_sdk import RobotBase, PerceptionBase, ControlBase

class JetsonPerception(PerceptionBase):
    def __init__(self, robot_id):
        super().__init__(robot_id)
        self.nvblox = NvbloxNode()  # Hardware-specific
        self.camera = RealSenseDriver()
    
    def run(self):
        while True:
            rgb, depth = self.camera.get_frames()
            self.publish_image(rgb, depth)
            
            tsdf = self.nvblox.update(depth)
            self.publish_tsdf(tsdf)

class JetsonControl(ControlBase):
    def __init__(self, robot_id):
        super().__init__(robot_id)
        self.vla = load_vla_model()
        self.subscribe_missions(self.on_mission)
    
    def on_mission(self, mission):
        action = self.vla.predict(mission["command"])
        self.send_subsystem_command("pan_tilt", action)

robot = RobotBase("jetson-01")
robot.register_capabilities(["pan_tilt_camera", "stereo_vision"])
perception = JetsonPerception("jetson-01")
control = JetsonControl("jetson-01")
```

## Continuous Learning Pipeline

```
┌──────────┐      ┌─────────┐      ┌──────────┐      ┌─────────┐
│  Robot   │─────▶│ Logging │─────▶│ Training │─────▶│  Model  │
│          │ MCAP │         │Event │          │  VLA │ Registry│
└──────────┘      └─────────┘      └──────────┘      └─────────┘
     ▲                 │                                    │
     │                 │ Novel scenario detected            │
     │                 ▼                                    │
     │            ┌─────────┐                               │
     │            │ Active  │                               │
     │            │Learning │                               │
     │            └─────────┘                               │
     │                                                      │
     └──────────────────────────────────────────────────────┘
                   Model update deployed
```

## Scalability

### Horizontal Scaling

- Add robots by deploying target repos with unique `HOST_ID`
- Add compute by starting services on additional hosts
- Zenoh router handles discovery and routing

### Data Sharding

- Each robot maintains local TSDF
- Digital twin merges incrementally
- Logs partitioned by robot and time

### Load Balancing

- Dispatch routes based on capability and current load
- Training can run on any GPU-equipped host
- Planning distributes across available compute

## Security Considerations

- Zenoh supports TLS for encrypted communication
- Access control via Zenoh router configuration
- Capability-based access: robots can only execute missions they advertise
- Network segmentation: isolate robot network from internet

## Next Steps

- [Building Robots](building_robots.md) - Implement a target repo
- [Interface Specifications](interfaces.md) - Detailed interface docs
- [Deployment Guide](deployment.md) - Deploy the platform
