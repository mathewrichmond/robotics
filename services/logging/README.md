# Logging Service

MCAP-based logging with active learning event detection.

## Features
- Records all robot data to MCAP format
- Detects high-entropy and novel events
- Optional cloud upload (S3, SMB, NFS)
- Zstd compression

## Topics Recorded
- `/robot/*/sensors/**` - All sensor data
- `/robot/*/perception/**` - Perception outputs
- `/robot/*/mission/**` - Mission commands/status
- `/robot/*/subsystem/**` - Subsystem commands

## Running
```bash
docker run -v /data/mcap:/data/mcap robotics/logging:latest
```

## Event Detection
Publishes to `/logging/events` when:
- VLA output entropy > threshold
- Novel geometry detected in TSDF
- Mission failures
