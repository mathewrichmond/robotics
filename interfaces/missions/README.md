# Mission Interface

Standardized interface for high-level mission commands and status reporting.

## Topic Namespace

All mission communication uses:
```
/robot/{robot_id}/mission/*
```

## Topics

### Mission Command
- **Topic**: `/robot/{robot_id}/mission/command`
- **Type**: `Mission.msg`
- **Direction**: Dispatch → Robot
- **Description**: High-level mission commands

### Mission Status
- **Topic**: `/robot/{robot_id}/mission/status`
- **Type**: `MissionStatus.msg`
- **Direction**: Robot → Dispatch
- **Description**: Ongoing mission progress updates

### Mission Result
- **Topic**: `/robot/{robot_id}/mission/result`
- **Type**: `MissionResult.msg`
- **Direction**: Robot → Dispatch
- **Description**: Final mission outcome

## Mission Flow

```
1. Dispatch sends mission → /robot/robot-01/mission/command
2. Robot acknowledges → /robot/robot-01/mission/status (state: "in_progress")
3. Robot updates progress → /robot/robot-01/mission/status (progress: 0.5)
4. Robot completes → /robot/robot-01/mission/result
```

## Mission States

- `pending`: Mission received, not started
- `in_progress`: Mission actively being executed
- `completed`: Mission successfully completed
- `failed`: Mission failed
- `cancelled`: Mission cancelled by user

## Message Definitions

See `msg/` directory for ROS2 message definitions.

## Example: Complete Mission Flow

### Dispatch Sends Mission

```python
mission = {
    "mission_id": "m-001",
    "command": "Check if TV is on",
    "required_capabilities": ["vision_3d", "screen_detection"],
    "priority": 2,
    "timeout": 60.0
}

bridge.publish("/robot/robot-01/mission/command", json.dumps(mission).encode())
```

### Robot Processes Mission

```python
from robotics_sdk import ControlBase

class MyControl(ControlBase):
    def mission_callback(self, mission):
        mission_id = mission["mission_id"]
        
        # Acknowledge
        self.publish_mission_status(
            mission_id, "in_progress", 0.0, "Starting mission"
        )
        
        # Execute (use VLA to generate actions)
        actions = self.vla.infer(mission["command"])
        self.publish_subsystem_command("pan_tilt", actions)
        
        # Update progress
        self.publish_mission_status(
            mission_id, "in_progress", 0.5, "Positioning cameras"
        )
        
        # Complete
        self.publish_mission_result(
            mission_id, "TV is ON", confidence=0.95
        )

control = MyControl("robot-01")
control.subscribe_missions(control.mission_callback)
```

## Natural Language Commands

The `command` field supports natural language:

- "Check if TV is on"
- "Navigate to the kitchen"
- "Find the red cup"
- "Inspect the shelf at height 1.5m"

The robot's VLA translates these into subsystem commands.

## Required Capabilities

Missions specify `required_capabilities` that robots must have:

- `vision_3d`: 3D vision capability
- `pan_tilt_cameras`: Articulated cameras
- `screen_detection`: Can detect screens/displays
- `object_detection`: Generic object detection
- `indoor_navigation`: Indoor navigation
- `outdoor_navigation`: Outdoor navigation
- `manipulation`: Can manipulate objects

Dispatch uses these to route missions to capable robots.
