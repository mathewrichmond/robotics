# Sensor Data Interface

Standardized interface for sensor data and perception outputs.

## Topic Namespace

All sensor data is published under:
```
/robot/{robot_id}/sensors/*
/robot/{robot_id}/perception/*
```

## Topics

### Raw Sensor Data

#### Camera Images
- **Topic**: `/robot/{robot_id}/sensors/camera/{camera_name}/image`
- **Type**: `sensor_msgs/Image` (ROS2 standard)
- **Description**: Raw camera images

#### Depth Images
- **Topic**: `/robot/{robot_id}/sensors/depth/{camera_name}/depth`
- **Type**: `sensor_msgs/Image` (ROS2 standard)
- **Description**: Depth images from depth sensors

#### IMU Data
- **Topic**: `/robot/{robot_id}/sensors/imu/data`
- **Type**: `sensor_msgs/Imu` (ROS2 standard)
- **Description**: IMU measurements

### Perception Outputs

#### TSDF Updates
- **Topic**: `/robot/{robot_id}/perception/tsdf`
- **Type**: `TSDFUpdate.msg`
- **Description**: Incremental TSDF updates for the digital twin

#### ESDF
- **Topic**: `/robot/{robot_id}/perception/esdf`
- **Type**: `ESDF.msg`
- **Description**: Euclidean Signed Distance Field for planning

#### Robot Pose
- **Topic**: `/robot/{robot_id}/perception/pose`
- **Type**: `RobotPose.msg`
- **Description**: Robot pose estimate in global frame

## Message Definitions

See `msg/` directory for ROS2 message definitions.

## Implementation Requirements

All robot perception implementations must:

1. Publish raw sensor data at appropriate rates (e.g., 30 Hz for cameras)
2. Publish TSDF updates when significant changes occur
3. Publish ESDF at planning rate (e.g., 10 Hz)
4. Publish pose estimates with accurate timestamps
5. Use consistent global frame for all pose data

## Example Usage

### Publishing (in robot implementation)

```python
from robotics_sdk import PerceptionBase

class MyPerception(PerceptionBase):
    def run(self):
        # Capture and publish raw data
        image = self.camera.capture()
        self.publish_image("left", image)
        
        # Generate and publish TSDF
        tsdf = self.nvblox.update(depth)
        self.publish_tsdf(tsdf)
        
        # Publish pose
        pose = {
            "x": 1.0, "y": 2.0, "z": 0.0,
            "qx": 0.0, "qy": 0.0, "qz": 0.0, "qw": 1.0,
            "timestamp": time.time()
        }
        self.publish_pose(pose)
```

### Subscribing (in service)

```python
from robotics_common import create_zenoh_session, ZenohBridge

session = create_zenoh_session()
bridge = ZenohBridge(session)

def tsdf_callback(sample):
    tsdf_data = sample.payload
    # Process TSDF update
    process_tsdf(tsdf_data)

bridge.subscribe("/robot/*/perception/tsdf", tsdf_callback)
```
