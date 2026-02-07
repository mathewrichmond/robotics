# Subsystem Interface

Standardized interface for robot subsystem control.

## Topic Namespace

All subsystem commands use:
```
/robot/{robot_id}/subsystem/{subsystem_name}/goal
```

## Common Subsystems

### Pan-Tilt
- **Topic**: `/robot/{robot_id}/subsystem/pan_tilt/goal`
- **Type**: `PanTiltGoal.msg`
- **Description**: Control articulated camera mounts

### Base Control
- **Topic**: `/robot/{robot_id}/subsystem/base/cmd_vel`
- **Type**: `BaseVelocity.msg`
- **Description**: Mobile base velocity commands

### Gripper
- **Topic**: `/robot/{robot_id}/subsystem/gripper/cmd`
- **Type**: `GripperCommand.msg`
- **Description**: Gripper open/close commands

## Hierarchical Control

The VLA outputs high-level actions that are decoded into subsystem commands:

```
VLA Output: "look at object at (x, y, z)"
     ↓
Action Decoder: Computes pan/tilt angles
     ↓
Subsystem Command: PanTiltGoal(pan=30, tilt=10)
     ↓
Hardware Driver: Moves servos to angles
```

## Message Definitions

See `msg/` directory for ROS2 message definitions.

## Example: Pan-Tilt Control

### VLA-Level Control

```python
from robotics_sdk import ControlBase

class MyControl(ControlBase):
    def mission_callback(self, mission):
        # VLA generates high-level action
        vla_output = self.vla.infer(mission["command"])
        
        # Action decoder converts to subsystem commands
        pan_tilt_cmd = self.action_decoder.decode(vla_output)
        
        # Publish to subsystem
        self.publish_subsystem_command("pan_tilt", {
            "camera_name": "left",
            "pan": pan_tilt_cmd["pan"],
            "tilt": pan_tilt_cmd["tilt"],
            "duration": 1.0
        })
```

### Hardware-Level Control

```python
# In hardware driver (target repo)
def pantilt_callback(sample):
    cmd = json.loads(sample.payload.decode())
    
    # Send to servo controller
    servo.set_position(
        pan_id=1,
        angle=cmd["pan"],
        speed=cmd.get("duration", 1.0)
    )
    servo.set_position(
        tilt_id=2,
        angle=cmd["tilt"],
        speed=cmd.get("duration", 1.0)
    )

bridge.subscribe("/robot/robot-01/subsystem/pan_tilt/goal", pantilt_callback)
```

## Subsystem Abstraction

Different robots can have different subsystems, but common ones include:

- `pan_tilt`: Articulated camera mount
- `base`: Mobile base (differential drive, mecanum, etc.)
- `arm`: Robotic arm
- `gripper`: End effector
- `head`: Pan-tilt head
- `torso`: Height adjustment

## Implementation Notes

1. **Action Decoding**: The action decoder is robot-specific and lives in the target repo
2. **Hardware Drivers**: Subscribe to subsystem topics and execute commands
3. **Safety Layers**: Can intercept subsystem commands for collision avoidance
4. **Coordinate Frames**: Subsystem commands can be in local or global frame (specified in message)
