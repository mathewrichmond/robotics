# Mission Result Message
# Final outcome of mission execution

# Header with timestamp
std_msgs/Header header

# Mission identifier
string mission_id

# Robot identifier
string robot_id

# Result description
string result

# Confidence score (0.0 to 1.0)
float32 confidence

# Detailed results (JSON string)
string details

# Success flag
bool success

# Execution time in seconds
float32 execution_time
