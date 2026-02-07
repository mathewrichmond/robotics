# Pan-Tilt Goal Message
# Command for articulated camera mount

# Header with timestamp
std_msgs/Header header

# Camera identifier
string camera_name

# Pan angle in degrees (-180 to 180)
# Positive = right, Negative = left
float32 pan

# Tilt angle in degrees (-90 to 90)
# Positive = up, Negative = down
float32 tilt

# Duration to reach goal (seconds)
float32 duration

# Motion profile
string profile  # "linear", "smooth", "fast"
