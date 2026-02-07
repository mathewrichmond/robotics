# Base Velocity Command Message
# For mobile base control

# Header with timestamp
std_msgs/Header header

# Linear velocity (m/s)
geometry_msgs/Vector3 linear

# Angular velocity (rad/s)
geometry_msgs/Vector3 angular

# Command in global frame vs local frame
bool use_global_frame
