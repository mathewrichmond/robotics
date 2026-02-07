# Gripper Command Message
# For gripper/end effector control

# Header with timestamp
std_msgs/Header header

# Gripper identifier (for multi-gripper systems)
string gripper_name

# Position (0.0 = closed, 1.0 = fully open)
float32 position

# Force/torque limit (N or Nm)
float32 max_effort

# Speed (0.0 to 1.0)
float32 speed
