# Building Robots with Target Repos

This guide shows how to create a target repository that implements a robot using the `robotics` framework.

## Overview

Target repos contain **hardware-specific** code:
- Perception (camera drivers, nvblox, pose estimation)
- Control (VLA inference, subsystem control)
- Hardware drivers (servos, motors, etc.)

The `robotics` framework provides:
- SDK base classes (`RobotBase`, `PerceptionBase`, `ControlBase`)
- Utilities (`robotics_common`)
- Standardized interfaces

## Target Repo Structure

```
jetson-orin-nano/          # Example target repo
├── docker-compose.yaml    # Robot services
├── .env                   # Host configuration
├── config/
│   └── robot_config.yaml  # Robot-specific config
├── perception/
│   ├── Dockerfile
│   ├── src/
│   │   └── main.py        # Implements PerceptionBase
│   └── requirements.txt
├── control/
│   ├── Dockerfile
│   ├── src/
│   │   └── main.py        # Implements ControlBase
│   └── requirements.txt
└── drivers/               # Hardware-specific drivers
    ├── pantilt/
    └── realsense/
```

## Step 1: Create Target Repo

```bash
# Create new repo
mkdir jetson-orin-nano
cd jetson-orin-nano
git init

# Add robotics framework as dependency
cat > requirements.txt <<EOF
robotics_common @ git+https://github.com/user/robotics.git#subdirectory=common/robotics_common
robotics_sdk @ git+https://github.com/user/robotics.git#subdirectory=common/robotics_sdk
EOF

# Or use local path during development
pip install -e ../robotics
```

## Step 2: Define Robot Configuration

```yaml
# config/robot_config.yaml
robot_id: jetson-01

capabilities:
  - pan_tilt_camera
  - stereo_vision
  - mobile_base
  - object_detection

sensors:
  camera_left:
    type: realsense_d435i
    frame_id: camera_left_link
    serial: 12345678
  camera_right:
    type: realsense_d435i
    frame_id: camera_right_link
    serial: 87654321
  imu:
    type: bmi088
    frame_id: base_imu_link

actuators:
  pan_tilt:
    type: dynamixel_ax12
    pan_id: 1
    tilt_id: 2
    port: /dev/ttyUSB0
  base:
    type: differential_drive
    left_motor: /dev/ttyACM0
    right_motor: /dev/ttyACM1

perception:
  nvblox:
    voxel_size: 0.05  # meters
    truncation_distance: 0.4
  pose_estimation:
    method: visual_inertial
    imu_topic: /robot/jetson-01/sensors/imu
```

## Step 3: Implement Perception

```python
# perception/src/main.py
import os, yaml, logging
from pathlib import Path
from robotics_sdk import PerceptionBase
import pyrealsense2 as rs
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("perception")

class JetsonPerception(PerceptionBase):
    def __init__(self, robot_id, config):
        super().__init__(robot_id)
        self.config = config
        
        # Initialize RealSense cameras
        self.cameras = {}
        for name, sensor_cfg in config["sensors"].items():
            if sensor_cfg["type"].startswith("realsense"):
                self.cameras[name] = self._init_camera(sensor_cfg)
        
        # Initialize nvblox (GPU-accelerated TSDF)
        # This would use isaac_ros_nvblox in real implementation
        logger.info("Initializing nvblox TSDF...")
        
        logger.info(f"Perception initialized for {robot_id}")
    
    def _init_camera(self, cfg):
        pipeline = rs.pipeline()
        config = rs.config()
        config.enable_device(cfg["serial"])
        config.enable_stream(rs.stream.color, 640, 480, rs.format.rgb8, 30)
        config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
        pipeline.start(config)
        return pipeline
    
    def run(self):
        logger.info("Starting perception loop")
        
        while True:
            # Capture frames from both cameras
            for name, pipeline in self.cameras.items():
                frames = pipeline.wait_for_frames()
                color = np.asanyarray(frames.get_color_frame().get_data())
                depth = np.asanyarray(frames.get_depth_frame().get_data())
                
                # Publish raw sensor data
                self.publish_image(color, depth, camera_id=name)
            
            # Update nvblox TSDF
            # In real implementation, this would call isaac_ros_nvblox
            tsdf_update = self._generate_tsdf_update()
            self.publish_tsdf(tsdf_update)
            
            # Publish pose estimate
            pose = self._estimate_pose()
            self.publish_pose(pose)
    
    def _generate_tsdf_update(self):
        # Placeholder - real implementation uses nvblox
        return {"voxels": [], "origin": [0, 0, 0]}
    
    def _estimate_pose(self):
        # Placeholder - real implementation uses VIO or factor graph
        return {
            "position": [0, 0, 0],
            "orientation": [0, 0, 0, 1],
            "covariance": [0] * 36
        }

def main():
    config = yaml.safe_load(open(Path(__file__).parent.parent / "config" / "robot_config.yaml"))
    robot_id = config["robot_id"]
    
    perception = JetsonPerception(robot_id, config)
    perception.run()

if __name__ == "__main__":
    main()
```

## Step 4: Implement Control

```python
# control/src/main.py
import os, yaml, logging
from pathlib import Path
from robotics_sdk import ControlBase, RobotBase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("control")

class JetsonControl(ControlBase):
    def __init__(self, robot_id, config):
        super().__init__(robot_id)
        self.config = config
        
        # Load VLA model
        logger.info("Loading VLA model...")
        # In real implementation: self.vla = load_octo_vla()
        
        # Initialize hardware drivers
        self.pan_tilt = self._init_pan_tilt()
        
        # Subscribe to missions
        self.subscribe_missions(self.on_mission)
        
        logger.info(f"Control initialized for {robot_id}")
    
    def _init_pan_tilt(self):
        # In real implementation, initialize Dynamixel SDK
        logger.info("Initializing pan-tilt actuator")
        return None
    
    def on_mission(self, mission):
        logger.info(f"Received mission: {mission['command']}")
        
        # Update mission status
        self.publish_mission_status(mission["mission_id"], "in_progress", 0)
        
        # VLA inference
        action = self._vla_predict(mission["command"])
        
        # Execute action
        success = self._execute_action(action)
        
        # Report result
        result = "success" if success else "failed"
        self.publish_mission_result(
            mission["mission_id"],
            result,
            {"action_taken": action}
        )
    
    def _vla_predict(self, command):
        # Placeholder - real implementation uses Octo/OpenVLA
        logger.info(f"VLA processing: {command}")
        return {"subsystem": "pan_tilt", "pan": 30, "tilt": 10}
    
    def _execute_action(self, action):
        if action["subsystem"] == "pan_tilt":
            self.send_subsystem_command("pan_tilt", {
                "pan": action["pan"],
                "tilt": action["tilt"]
            })
            return True
        return False
    
    def run(self):
        logger.info("Control loop started, waiting for missions...")
        import signal
        signal.pause()

def main():
    config = yaml.safe_load(open(Path(__file__).parent.parent / "config" / "robot_config.yaml"))
    robot_id = config["robot_id"]
    
    # Register robot with platform
    robot = RobotBase(robot_id)
    robot.register_capabilities(
        capabilities=config["capabilities"],
        sensors=config["sensors"],
        actuators=config["actuators"]
    )
    
    # Start control
    control = JetsonControl(robot_id, config)
    control.run()

if __name__ == "__main__":
    main()
```

## Step 5: Create Docker Services

```yaml
# docker-compose.yaml
version: '3.8'

services:
  perception:
    build: ./perception
    image: jetson-orin-nano/perception:latest
    privileged: true  # For camera access
    network_mode: host
    runtime: nvidia
    environment:
      - ZENOH_ROUTER=${ZENOH_ROUTER}
      - HOST_ID=${HOST_ID}
    volumes:
      - ./config:/app/config:ro
      - /dev:/dev  # Hardware access
    restart: unless-stopped

  control:
    build: ./control
    image: jetson-orin-nano/control:latest
    network_mode: host
    runtime: nvidia
    environment:
      - ZENOH_ROUTER=${ZENOH_ROUTER}
      - HOST_ID=${HOST_ID}
    volumes:
      - ./config:/app/config:ro
      - /data/models:/data/models:ro  # VLA model checkpoints
    depends_on:
      - perception
    restart: unless-stopped
```

## Step 6: Configure Environment

```bash
# .env
HOST_ID=jetson-01
HOST_ROLE=robot
ZENOH_ROUTER=tcp/192.168.1.100:7447  # Server IP

DATA_PATH=/data
MCAP_PATH=/data/mcap
MODEL_PATH=/data/models
```

## Step 7: Deploy

```bash
# Build images
docker-compose build

# Start robot services
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f
```

## Step 8: Verify Registration

From the server (where dispatch runs):

```bash
# Check if robot registered
curl http://localhost:5000/api/v1/robots

# Should show:
# {
#   "robots": [
#     {
#       "robot_id": "jetson-01",
#       "capabilities": ["pan_tilt_camera", "stereo_vision", ...],
#       "last_seen": "2024-01-15T10:30:00Z"
#     }
#   ]
# }
```

## Testing

### Submit a Test Mission

```bash
curl -X POST http://localhost:5000/api/v1/missions \
  -H "Content-Type: application/json" \
  -d '{
    "command": "Look around the room",
    "required_capabilities": ["pan_tilt_camera"],
    "priority": 3
  }'
```

### Monitor Execution

```bash
# Watch robot control logs
docker-compose logs -f control

# Check mission status
curl http://localhost:5000/api/v1/missions/<mission_id>
```

## Advanced Topics

### Custom Subsystems

Add new subsystems by publishing to standardized topics:

```python
# In control implementation
self.send_subsystem_command("custom_subsystem", {"param": "value"})
```

Define interface in `robotics/interfaces/subsystems/msg/CustomCommand.msg`.

### VLA Model Updates

Models are deployed via the training service:

```bash
# Training service publishes new checkpoint
# Robot control automatically loads latest from /data/models
```

### Simulation Testing

Test without hardware using the simulation service:

```yaml
# Use sim robot for testing
robot_id: sim-01
```

## Next Steps

- [Interface Specifications](interfaces.md) - Available message types
- [Mission Examples](mission_examples.md) - Try more complex missions
- [Deployment Guide](deployment.md) - Production deployment
