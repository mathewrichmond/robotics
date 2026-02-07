# ESDF Message
# Euclidean Signed Distance Field for planning and collision avoidance
# Provides distance-to-nearest-obstacle for efficient path planning

# Standard header with PTP-synchronized timestamp
std_msgs/Header header
  # header.stamp: PTP timestamp of ESDF computation
  # header.frame_id: Global frame for the ESDF

# Timestamp metadata (PTP validation)
float64 timestamp          # Timestamp in seconds since epoch (PTP)
int64 timestamp_ns         # Timestamp in nanoseconds since epoch
string clock_source        # Clock source: "ptp", "system", "mock"
bool ptp_synced           # True if using PTP clock

# Source identification
string robot_id           # Robot that generated this ESDF
uint32 sequence_number    # Monotonic sequence number for ordering

# ESDF parameters
float32 voxel_size        # Size of each voxel in meters
float32 max_distance      # Maximum distance computed (meters)
float32 min_distance      # Minimum distance (typically 0.0)

# Region of interest (ROI) - subset of global map relevant for planning
float32 roi_min_x         # Minimum X bound of ROI (meters)
float32 roi_min_y         # Minimum Y bound of ROI
float32 roi_min_z         # Minimum Z bound of ROI
float32 roi_max_x         # Maximum X bound of ROI
float32 roi_max_y         # Maximum Y bound of ROI
float32 roi_max_z         # Maximum Z bound of ROI

# Grid dimensions
int32 grid_size_x         # Number of voxels in X direction
int32 grid_size_y         # Number of voxels in Y direction
int32 grid_size_z         # Number of voxels in Z direction

# Distance field data (serialized)
# Format: 3D array of float32 distance values
# Layout: z-major order: for z, for y, for x: distance[x + y*size_x + z*size_x*size_y]
# Distance > 0: free space (distance to nearest obstacle)
# Distance = 0: on obstacle surface
# Distance < 0: inside obstacle (for safety margins)
bytes distance_data       # Serialized distance field

# Optional: Gradient vectors for trajectory optimization
bool has_gradients        # True if gradient data is included
bytes gradient_data       # Gradient vectors (3*float32 per voxel: dx, dy, dz)

# Obstacles layer for immediate collision checking
# Provides a binary occupancy grid derived from ESDF
bool has_obstacles        # True if obstacle layer is included
bytes obstacle_data       # Binary occupancy (1 byte per voxel: 0=free, 255=occupied)
float32 obstacle_threshold  # Distance threshold for obstacle classification

# Compression
string compression        # Compression type: "none", "zstd", "lz4"
uint32 uncompressed_distance_size  # Original distance data size
uint32 uncompressed_gradient_size  # Original gradient data size
uint32 uncompressed_obstacle_size  # Original obstacle data size

# Metadata
int32 total_voxels        # Total number of voxels in ESDF
int32 obstacle_voxels     # Number of occupied voxels
float32 computation_time_ms  # Time taken to compute ESDF from TSDF
