# Camera Array Message
# Describes a multi-camera system with articulated (pan/tilt) cameras
# Used for capability registration and sensor fusion

# Standard header with PTP-synchronized timestamp
std_msgs/Header header
  # header.stamp: PTP timestamp
  # header.frame_id: Base frame for camera array

# Timestamp metadata (PTP validation)
float64 timestamp          # Timestamp in seconds since epoch (PTP)
int64 timestamp_ns         # Timestamp in nanoseconds since epoch
string clock_source        # Clock source: "ptp", "system", "mock"
bool ptp_synced           # True if using PTP clock

# Source identification
string robot_id           # Robot identifier
string array_id           # Camera array identifier (e.g., "stereo_pantilt")

# Camera descriptors
CameraDescriptor[] cameras  # Array of camera descriptors

# Synchronization information
bool hardware_sync        # True if cameras are hardware-synchronized
float32 sync_tolerance_us  # Maximum time difference between frames (microseconds)
uint32 frame_number       # Current synchronized frame number

# Calibration status
bool is_calibrated        # True if all cameras are calibrated
float64 calibration_timestamp  # Timestamp of last calibration
string calibration_source  # Calibration source (e.g., "factory", "online", "manual")

================================================================================
MSG: CameraDescriptor
# Individual camera descriptor

# Camera identification
string camera_id          # Unique camera identifier (e.g., "left", "right", "front")
string camera_name        # Human-readable name
string camera_type        # Camera model (e.g., "realsense_d435i", "zed2")

# Camera capabilities
bool has_rgb              # True if camera provides RGB images
bool has_depth            # True if camera provides depth data
bool has_imu              # True if camera has integrated IMU
string[] supported_modes  # Supported capture modes (e.g., "720p30", "1080p60")

# Current camera state
string current_mode       # Currently active mode
bool is_active            # True if camera is currently capturing

# Articulation (pan/tilt) information
bool is_articulated       # True if camera is on pan/tilt mount
float32 pan_angle         # Current pan angle (degrees, 0 = forward)
float32 tilt_angle        # Current tilt angle (degrees, 0 = horizontal)
float32 pan_min           # Minimum pan angle (degrees)
float32 pan_max           # Maximum pan angle (degrees)
float32 tilt_min          # Minimum tilt angle (degrees)
float32 tilt_max          # Maximum tilt angle (degrees)
float32 pan_velocity      # Current pan velocity (degrees/sec)
float32 tilt_velocity     # Current tilt velocity (degrees/sec)

# Camera pose in robot base frame
geometry_msgs/Pose pose   # 6DOF pose of camera optical center
                          # Includes pan/tilt articulation

# Intrinsics (pinhole camera model)
bool has_intrinsics       # True if intrinsics are available
float32 fx                # Focal length X (pixels)
float32 fy                # Focal length Y (pixels)
float32 cx                # Principal point X (pixels)
float32 cy                # Principal point Y (pixels)
float32 width             # Image width (pixels)
float32 height            # Image height (pixels)
float32[] distortion      # Distortion coefficients (model-dependent)
string distortion_model   # Distortion model (e.g., "plumb_bob", "equidistant")

# Depth camera specific
bool is_depth_camera      # True if this is a depth camera
float32 depth_min_range   # Minimum depth range (meters)
float32 depth_max_range   # Maximum depth range (meters)
float32 depth_accuracy    # Depth accuracy at 1m (meters)

# Extrinsics to other cameras (for stereo pairs)
string[] paired_camera_ids  # IDs of cameras in stereo/multi-camera rig
geometry_msgs/Transform[] transforms_to_paired  # Transforms to paired cameras
