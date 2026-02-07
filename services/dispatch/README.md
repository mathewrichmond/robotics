# Dispatch Service

System-level mission dispatcher with capability-based routing.

## Overview

The Dispatch Service routes high-level missions to capable robots based on their registered capabilities.

## Features

- **Capability-based routing**: Automatically finds robots with required capabilities
- **REST API**: HTTP API for mission submission and status monitoring
- **Mission queue**: Priority-based queue for managing concurrent missions
- **Fleet monitoring**: Real-time view of available robots and their capabilities

## Running the Service

### Using Docker

```bash
docker run -p 5000:5000 \
  -e ZENOH_ROUTER=tcp/server:7447 \
  robotics/dispatch:latest
```

### Running Locally

```bash
cd services/dispatch
pip install -r requirements.txt
python src/main.py
```

## REST API

### Submit Mission

**POST** `/missions`

```json
{
  "command": "Check if TV is on",
  "required_capabilities": ["vision_3d", "screen_detection"],
  "preferred_capabilities": ["pan_tilt_cameras"],
  "priority": 2,
  "timeout": 60.0
}
```

Response:
```json
{
  "mission_id": "m-a1b2c3d4",
  "robot_id": "robot-01",
  "status": "submitted",
  "capabilities_matched": ["vision_3d", "pan_tilt_cameras", "screen_detection"]
}
```

### Get Mission Status

**GET** `/missions/{mission_id}`

Response:
```json
{
  "mission_id": "m-a1b2c3d4",
  "robot_id": "robot-01",
  "command": "Check if TV is on",
  "status": {
    "state": "in_progress",
    "progress": 0.7,
    "current_action": "Analyzing screen state"
  },
  "submitted_at": 1709567890.123
}
```

### List Active Missions

**GET** `/missions`

Response:
```json
{
  "missions": [
    {
      "mission_id": "m-a1b2c3d4",
      "robot_id": "robot-01",
      "command": "Check if TV is on",
      "status": "in_progress"
    }
  ]
}
```

### List Available Robots

**GET** `/robots`

Response:
```json
{
  "robots": [
    {
      "robot_id": "robot-01",
      "robot_type": "pantilt_stereo",
      "capabilities": ["vision_3d", "pan_tilt_cameras", "screen_detection"],
      "sensors": {...},
      "actuators": {...}
    }
  ]
}
```

### Get Robot Details

**GET** `/robots/{robot_id}`

### Query Robots by Capability

**GET** `/capabilities/{capability}`

Returns all robots with the specified capability.

## Configuration

See `config/default.yaml` for configuration options:

- REST API host and port
- Capability matching parameters
- Mission queue settings
- Logging configuration

## Example Usage

```python
import requests

# Submit mission
response = requests.post("http://server-01:5000/missions", json={
    "command": "Check if TV is on",
    "required_capabilities": ["vision_3d", "screen_detection"]
})

mission = response.json()
mission_id = mission["mission_id"]

# Monitor status
while True:
    status_response = requests.get(f"http://server-01:5000/missions/{mission_id}")
    status = status_response.json()
    
    if status.get("result"):
        print(f"Mission complete: {status['result']['result']}")
        break
    
    time.sleep(1)
```

## Architecture

```
User/Client
     ↓ HTTP
Dispatch REST API
     ↓
Capability Matcher → Finds robot with required capabilities
     ↓
Mission Queue → Prioritizes and tracks missions
     ↓ Zenoh
Robot (via /robot/{robot_id}/mission/command)
```

## Environment Variables

- `ZENOH_ROUTER`: Zenoh router address (default: auto-discovery)
- `DISPATCH_PORT`: REST API port (default: 5000)
- `LOG_LEVEL`: Logging level (default: INFO)
