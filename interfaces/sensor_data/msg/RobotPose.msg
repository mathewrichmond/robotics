# Robot Pose Message
# Global frame pose estimate with uncertainty for factor graph integration

# Standard header with PTP-synchronized timestamp
std_msgs/Header header
  # header.stamp: PTP timestamp of pose estimate
  # header.frame_id: Global reference frame (e.g., "map", "world")

# Timestamp metadata (PTP validation)
float64 timestamp          # Timestamp in seconds since epoch (PTP)
int64 timestamp_ns         # Timestamp in nanoseconds since epoch
string clock_source        # Clock source: "ptp", "system", "mock"
bool ptp_synced           # True if using PTP clock

# Source identification
string robot_id           # Robot identifier
uint32 sequence_number    # Monotonic sequence number for ordering

# Pose estimate (position and orientation)
float64 x                 # X position in global frame (meters)
float64 y                 # Y position in global frame (meters)
float64 z                 # Z position in global frame (meters)
float64 qx                # Quaternion X component
float64 qy                # Quaternion Y component
float64 qz                # Quaternion Z component
float64 qw                # Quaternion W component (scalar part)

# Covariance matrix (6x6) for position and orientation uncertainty
# Order: [x, y, z, roll, pitch, yaw]
# Row-major layout: [cov(x,x), cov(x,y), ..., cov(yaw,yaw)]
float64[36] covariance    # 6x6 covariance matrix (position + orientation)

# Pose source and quality
string source_type        # Source of pose estimate:
                          # "visual_slam"     - Visual SLAM (camera-based)
                          # "icp"             - ICP alignment to map
                          # "odometry"        - Wheel/IMU odometry
                          # "gps"             - GPS (outdoor robots)
                          # "fusion"          - Multi-sensor fusion
                          # "loop_closure"    - After loop closure correction
                          # "factor_graph"    - Factor graph optimization result

float32 confidence        # Confidence score [0.0, 1.0]
float32 tracking_quality  # Visual tracking quality [0.0, 1.0] (if applicable)

# Velocity estimate (optional)
bool has_velocity         # True if velocity is included
float32 vx                # Linear velocity X (m/s)
float32 vy                # Linear velocity Y (m/s)
float32 vz                # Linear velocity Z (m/s)
float32 wx                # Angular velocity roll (rad/s)
float32 wy                # Angular velocity pitch (rad/s)
float32 wz                # Angular velocity yaw (rad/s)

# Factor graph integration metadata
bool is_keyframe          # True if this pose should be a keyframe in factor graph
int32 loop_closure_id     # ID of loop closure (if this pose resulted from closure)
int32[] observed_landmark_ids  # IDs of landmarks observed from this pose
