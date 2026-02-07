# Capability Registration Interface

Standardized interface for robot capability registration and discovery.

## Topic Namespace

Capability registration uses:
```
/capabilities/robot/{robot_id}
```

## Registration Flow

1. Robot starts up
2. Reads `config/capabilities.yaml` from target repo
3. Publishes capabilities to `/capabilities/robot/{robot_id}`
4. Dispatch service subscribes to `/capabilities/robot/*`
5. Dispatch maintains registry of available robots

## Capability Schema

See `schema.yaml` for the capability registration format.

## Standard Capabilities

### Vision Capabilities
- `vision_3d`: Can perceive 3D environment (depth sensors, stereo)
- `vision_2d`: 2D vision only
- `pan_tilt_cameras`: Has articulated cameras
- `fixed_cameras`: Cameras are fixed to body

### Sensing Capabilities
- `lidar`: Has LiDAR sensor
- `radar`: Has radar sensor
- `thermal`: Thermal imaging
- `audio`: Microphone array

### Navigation Capabilities
- `indoor_navigation`: Can navigate indoors
- `outdoor_navigation`: Can navigate outdoors
- `stair_climbing`: Can traverse stairs
- `rough_terrain`: Can handle rough terrain

### Detection Capabilities
- `object_detection`: Generic object detection
- `screen_detection`: Can detect screens/displays
- `person_detection`: People detection
- `text_recognition`: OCR capability

### Manipulation Capabilities
- `manipulation`: Has manipulator/arm
- `grasping`: Can grasp objects
- `fine_manipulation`: Precision manipulation

## Example Capability File

```yaml
# In target repo: config/capabilities.yaml
robot_id: robot-01
robot_type: pantilt_stereo

capabilities:
  - vision_3d
  - pan_tilt_cameras
  - indoor_navigation
  - object_detection
  - screen_detection

sensors:
  cameras:
    - name: left
      type: realsense_d435
      pan_range: [-90, 90]
      tilt_range: [-45, 45]
    - name: right
      type: realsense_d435
      pan_range: [-90, 90]
      tilt_range: [-45, 45]
  
  depth_sensors:
    - name: left_depth
      type: realsense_d435_depth
      range: [0.3, 10.0]
    - name: right_depth
      type: realsense_d435_depth
      range: [0.3, 10.0]
  
  imu:
    type: generic_imu
    rate: 100  # Hz

actuators:
  pan_tilt:
    - name: left_pan_tilt
      type: dynamixel_servo
      pan_id: 1
      tilt_id: 2
    - name: right_pan_tilt
      type: dynamixel_servo
      pan_id: 3
      tilt_id: 4
  
  base:
    type: differential_drive
    max_velocity: 1.0  # m/s
    max_angular_velocity: 1.57  # rad/s

global_frame_origin:
  x: 0.0
  y: 0.0
  z: 0.0
  reference: "Living room corner"
```

## Capability Matching

Dispatch service uses capability matching to route missions:

```python
# In dispatch service
class CapabilityMatcher:
    def find_robots(self, requires: List[str], prefers: List[str] = []):
        """Find robots with required capabilities, prefer those with preferred."""
        # Query all registered robots
        all_robots = self.query_capabilities()
        
        # Filter by required capabilities
        capable_robots = [
            r for r in all_robots
            if all(cap in r["capabilities"] for cap in requires)
        ]
        
        # Rank by preferred capabilities
        if prefers:
            capable_robots.sort(
                key=lambda r: sum(1 for p in prefers if p in r["capabilities"]),
                reverse=True
            )
        
        return capable_robots
```

## Usage in Robot Implementation

```python
from robotics_sdk import RobotBase
import yaml

# Load capabilities from config
with open("config/capabilities.yaml") as f:
    cap_config = yaml.safe_load(f)

# Create robot
robot = RobotBase(
    robot_id=cap_config["robot_id"],
    capabilities=cap_config["capabilities"]
)

# Register with dispatch
robot.register_capabilities(
    sensors=cap_config.get("sensors"),
    actuators=cap_config.get("actuators")
)

robot.start()
```

## Dynamic Capability Updates

Robots can update capabilities at runtime:

```python
# Add new capability after calibration
robot.capabilities.append("precision_positioning")
robot.register_capabilities()

# Remove capability if hardware fails
robot.capabilities.remove("pan_tilt_cameras")
robot.register_capabilities()
```

Dispatch automatically sees updated capabilities.
