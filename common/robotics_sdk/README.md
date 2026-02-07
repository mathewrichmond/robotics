# Robotics SDK

Base classes for building robot implementations in target repositories.

## Overview

The Robotics SDK provides abstract base classes that robot implementations must inherit from. This ensures all robots implement standardized interfaces for communication with platform-agnostic services.

## Base Classes

### RobotBase

Main entry point for robot implementations. Handles capability registration and lifecycle management.

```python
from robotics_sdk import RobotBase

class MyRobot(RobotBase):
    def __init__(self, robot_id: str, capabilities: list):
        super().__init__(robot_id, capabilities)
        # Initialize robot-specific components
    
    def start(self):
        # Start all robot components
        super().start()
```

### PerceptionBase

Base class for perception implementations. Provides standard methods for publishing sensor data and TSDF updates.

```python
from robotics_sdk import PerceptionBase

class MyPerception(PerceptionBase):
    def __init__(self, robot_id: str):
        super().__init__(robot_id)
        # Initialize cameras, nvblox, etc.
    
    def run(self):
        # Process sensor data
        tsdf_data = self.generate_tsdf()
        self.publish_tsdf(tsdf_data)
        
        pose = self.estimate_pose()
        self.publish_pose(pose)
```

### ControlBase

Base class for control implementations. Handles mission subscriptions and subsystem command publishing.

```python
from robotics_sdk import ControlBase

class MyControl(ControlBase):
    def __init__(self, robot_id: str):
        super().__init__(robot_id)
        # Initialize VLA, action decoder, etc.
    
    def process_mission(self, mission):
        # VLA inference
        actions = self.vla.infer(mission)
        
        # Publish to subsystems
        self.publish_subsystem_command("pan_tilt", actions)
```

## Interface Compliance

All robot implementations must:

1. Publish sensor data to `/robot/{robot_id}/sensors/*`
2. Publish perception outputs to `/robot/{robot_id}/perception/*`
3. Subscribe to missions on `/robot/{robot_id}/mission/command`
4. Publish mission status to `/robot/{robot_id}/mission/status`
5. Publish subsystem commands to `/robot/{robot_id}/subsystem/*`

## Example: Complete Robot Implementation

```python
from robotics_sdk import RobotBase, PerceptionBase, ControlBase

class MyPerception(PerceptionBase):
    def run(self):
        while self.running:
            # Capture and process sensor data
            image = self.camera.capture()
            depth = self.depth_sensor.capture()
            
            # Publish raw data
            self.publish_image("left", image)
            self.publish_depth("left", depth)
            
            # Generate and publish TSDF
            tsdf = self.nvblox.update(depth)
            self.publish_tsdf(tsdf)

class MyControl(ControlBase):
    def process_mission(self, mission):
        # Use VLA to generate high-level actions
        actions = self.vla.infer(mission.command)
        
        # Decode to subsystem commands
        pan_tilt_cmd = self.action_decoder(actions)
        
        # Publish to hardware
        self.publish_subsystem_command("pan_tilt", pan_tilt_cmd)
        
        # Report status
        self.publish_mission_status(mission.id, "in_progress", 0.5)

class MyRobot(RobotBase):
    def __init__(self, robot_id: str):
        capabilities = ["vision_3d", "pan_tilt_cameras"]
        super().__init__(robot_id, capabilities)
        
        self.perception = MyPerception(robot_id)
        self.control = MyControl(robot_id)
    
    def start(self):
        super().start()
        self.perception.start()
        self.control.start()

# Usage
robot = MyRobot("robot-01")
robot.start()
```

## See Also

- [Interface Specifications](../../docs/interfaces.md)
- [Building Robots Guide](../../docs/building_robots.md)
