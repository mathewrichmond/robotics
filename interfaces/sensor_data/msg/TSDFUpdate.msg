# TSDF Update Message
# Incremental TSDF (Truncated Signed Distance Function) updates from nvblox
# This message contains voxel block updates for efficient incremental mapping

# Standard header with PTP-synchronized timestamp
std_msgs/Header header
  # header.stamp: PTP timestamp of update
  # header.frame_id: Global frame for the TSDF

# Timestamp metadata (PTP validation)
float64 timestamp          # Timestamp in seconds since epoch (PTP)
int64 timestamp_ns         # Timestamp in nanoseconds since epoch
string clock_source        # Clock source: "ptp", "system", "mock"
bool ptp_synced           # True if using PTP clock

# Source identification
string robot_id           # Robot that generated this update
string camera_id          # Camera/sensor that captured the data
uint32 sequence_number    # Monotonic sequence number for ordering

# TSDF parameters
float32 voxel_size        # Size of each voxel in meters (e.g., 0.05 = 5cm)
float32 truncation_distance  # TSDF truncation distance in meters

# Voxel block structure
# Each block is a 3D grid of voxels (typically 8x8x8 or 16x16x16)
int32 block_size          # Voxels per block dimension (e.g., 8 for 8x8x8)
int32[] block_indices_x   # X indices of updated blocks (in block coordinates)
int32[] block_indices_y   # Y indices of updated blocks
int32[] block_indices_z   # Z indices of updated blocks

# Voxel data (serialized)
# Format: For each block, contains distance and weight values
# Array layout: [block0_voxels..., block1_voxels..., ...]
# Each voxel: float32 distance, float32 weight
bytes voxel_data          # Serialized voxel distance and weight data

# Optional: Color data for textured reconstruction
bool has_color            # True if color data is included
bytes color_data          # RGB8 color per voxel (if has_color=true)

# Compression
string compression        # Compression type: "none", "zstd", "lz4"
uint32 uncompressed_size  # Original size before compression (for validation)

# Metadata
int32 num_blocks          # Total number of blocks in this update
int32 total_voxels        # Total number of voxels updated
float32 update_duration_ms  # Time taken to compute this update
