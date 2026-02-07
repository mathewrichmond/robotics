# Mission Status Message
# Progress updates from robot to dispatch

# Header with timestamp
std_msgs/Header header

# Mission identifier
string mission_id

# Robot identifier
string robot_id

# Mission state
string state  # "pending", "in_progress", "completed", "failed", "cancelled"

# Progress from 0.0 to 1.0
float32 progress

# Current action description
string current_action

# Error message (if failed)
string error_message
