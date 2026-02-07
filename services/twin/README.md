# Digital Twin Service

Multi-robot digital twin with map merging and state estimation.

## Overview

The Digital Twin Service maintains a unified 3D representation of the environment by merging TSDF data from multiple robots.

## Features

- **Multi-robot map merging**: Fuses TSDF updates from all robots
- **OpenUSD stage**: Stores world representation in Universal Scene Description format
- **GTSAM state estimation**: Factor graph-based pose optimization
- **Loop closure detection**: Uses semantic landmarks for drift correction
- **Global coordinate system**: All data in shared reference frame

## Running the Service

### Using Docker

```bash
docker run -v /data/twin:/data/twin \
  -e ZENOH_ROUTER=tcp/server:7447 \
  robotics/twin:latest
```

### Running Locally

```bash
cd services/twin
pip install -r requirements.txt
python src/main.py
```

## Input Topics

### TSDF Updates (from robots)
- **Topic**: `/robot/*/perception/tsdf`
- **Type**: TSDFUpdate
- **Description**: Incremental TSDF updates from robot perception

### Robot Poses (from robots)
- **Topic**: `/robot/*/perception/pose`
- **Type**: RobotPose
- **Description**: Robot pose estimates for state estimation

## Output Topics

### Global Map
- **Topic**: `/twin/global_map`
- **Type**: JSON (merged TSDF representation)
- **Rate**: 0.5 Hz (configurable)
- **Description**: Merged map from all robots

### Robot Poses
- **Topic**: `/twin/robot_poses`
- **Type**: JSON (all robot poses in global frame)
- **Rate**: 10 Hz (configurable)
- **Description**: Optimized robot poses after factor graph optimization

### Semantic Objects
- **Topic**: `/twin/semantic_objects`
- **Type**: JSON (detected objects with global poses)
- **Rate**: 1 Hz (configurable)
- **Description**: Objects detected across all robots

## Map Merging Algorithm

1. **Receive TSDF Update**: Robot publishes incremental TSDF
2. **Transform to Global**: Use robot pose to transform voxels to global frame
3. **Merge Voxels**: Weighted average with existing global map voxels
4. **Update Bounds**: Expand global map bounds if needed
5. **Publish Updates**: Publish merged map to subscribers

## State Estimation (GTSAM)

The factor graph includes:

- **Pose Factors**: Robot pose estimates from perception
- **Odometry Factors**: IMU integration between poses
- **Scan Matching Factors**: ICP alignment between TSDFs
- **Loop Closure Factors**: Semantic landmark matching

Optimization runs periodically to correct drift.

## Loop Closure Detection

Uses semantic landmarks (text, objects) for loop closure:

1. Robot detects landmark (e.g., "EXIT" sign)
2. Stores landmark with pose and features
3. When same landmark detected later, computes relative pose
4. Adds loop closure factor to GTSAM graph
5. Re-optimizes to correct accumulated drift

## Configuration

See `config/default.yaml` for all settings:

- USD stage storage path
- Map merging parameters (voxel size, merge distance)
- State estimation settings (optimization interval, ICP usage)
- Loop closure thresholds
- Publishing rates

## Storage

The USD stage is persisted to disk at configured intervals:

```
/data/twin/
├── stage.usd          # Main USD stage
├── stage.usd.backup   # Backup
└── metadata.yaml      # Metadata
```

## Dependencies

- **OpenUSD**: Universal Scene Description for scene representation
- **GTSAM**: Factor graph optimization for state estimation
- **trimesh**: Mesh processing utilities
- **rtree**: Spatial indexing for fast queries

## Performance Notes

- Map merging rate scales with number of robots
- State estimation optimization is O(n²) in number of poses
- For large fleets (>10 robots), consider distributed twin
- Memory usage depends on map size (typically 1GB per 100m³)

## Development

### Testing Without USD

The service includes fallback modes when USD is not installed:

- In-memory stage representation
- JSON-based map storage
- All functionality works, just without USD export

### Testing Without GTSAM

State estimation falls back to:

- Simple averaging of robot pose estimates
- No factor graph optimization
- Still functional for basic multi-robot mapping
