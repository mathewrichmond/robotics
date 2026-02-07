# Mission Command Message
# High-level mission sent from dispatch to robot

# Unique mission identifier
string mission_id

# Natural language command or structured command
string command

# Required capabilities for this mission
string[] required_capabilities

# Mission priority (1 = highest, 5 = lowest)
int32 priority

# Timeout in seconds (0 = no timeout)
float32 timeout

# Additional parameters (JSON string)
string parameters
