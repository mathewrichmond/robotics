"""
Base class for robot implementations.
"""

from typing import List, Optional
import yaml
from robotics_common import ZenohBridge, create_zenoh_session


class RobotBase:
    """Base class for all robot implementations."""
    
    def __init__(self, robot_id: str, capabilities: List[str], zenoh_router: Optional[str] = None):
        """
        Initialize robot base.
        
        Args:
            robot_id: Unique robot identifier
            capabilities: List of capability strings (e.g., ["vision_3d", "pan_tilt_cameras"])
            zenoh_router: Zenoh router address or None for auto-discovery
        """
        self.robot_id = robot_id
        self.capabilities = capabilities
        self.running = False
        
        # Initialize Zenoh session
        self.zenoh_session = create_zenoh_session(router=zenoh_router, mode="peer")
        self.zenoh_bridge = ZenohBridge(self.zenoh_session)
    
    def register_capabilities(self, sensors: dict = None, actuators: dict = None):
        """
        Register robot capabilities with dispatch service.
        
        Args:
            sensors: Sensor specifications dictionary
            actuators: Actuator specifications dictionary
        """
        capability_data = {
            "robot_id": self.robot_id,
            "capabilities": self.capabilities,
            "sensors": sensors or {},
            "actuators": actuators or {},
        }
        
        # Publish to capabilities topic
        key = f"/capabilities/robot/{self.robot_id}"
        value = yaml.dump(capability_data).encode('utf-8')
        self.zenoh_bridge.publish(key, value)
        
        print(f"[{self.robot_id}] Registered capabilities: {self.capabilities}")
    
    def start(self):
        """Start robot operation."""
        self.running = True
        print(f"[{self.robot_id}] Robot started")
    
    def stop(self):
        """Stop robot operation."""
        self.running = False
        self.zenoh_bridge.close()
        print(f"[{self.robot_id}] Robot stopped")
    
    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
