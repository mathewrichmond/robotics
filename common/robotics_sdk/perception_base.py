"""
Base class for perception implementations.
"""

from typing import Any, Dict
import json
from .robot_base import RobotBase


class PerceptionBase:
    """Base class for perception implementations."""
    
    def __init__(self, robot_id: str, zenoh_bridge=None):
        """
        Initialize perception base.
        
        Args:
            robot_id: Unique robot identifier
            zenoh_bridge: ZenohBridge instance (if None, creates new session)
        """
        self.robot_id = robot_id
        self.running = False
        
        if zenoh_bridge is None:
            from robotics_common import create_zenoh_session, ZenohBridge
            session = create_zenoh_session()
            self.zenoh_bridge = ZenohBridge(session)
        else:
            self.zenoh_bridge = zenoh_bridge
    
    def publish_tsdf(self, tsdf_data: bytes):
        """
        Publish TSDF updates to the digital twin.
        
        Args:
            tsdf_data: TSDF data (serialized)
        """
        key = f"/robot/{self.robot_id}/perception/tsdf"
        self.zenoh_bridge.publish(key, tsdf_data)
    
    def publish_esdf(self, esdf_data: bytes):
        """
        Publish ESDF for planning.
        
        Args:
            esdf_data: ESDF data (serialized)
        """
        key = f"/robot/{self.robot_id}/perception/esdf"
        self.zenoh_bridge.publish(key, esdf_data)
    
    def publish_pose(self, pose: Dict[str, Any]):
        """
        Publish robot pose estimate.
        
        Args:
            pose: Dict with keys: x, y, z, qx, qy, qz, qw, timestamp
        """
        key = f"/robot/{self.robot_id}/perception/pose"
        value = json.dumps(pose).encode('utf-8')
        self.zenoh_bridge.publish(key, value)
    
    def publish_image(self, camera_name: str, image_data: bytes):
        """
        Publish camera image.
        
        Args:
            camera_name: Camera identifier (e.g., "left", "right")
            image_data: Image data (serialized)
        """
        key = f"/robot/{self.robot_id}/sensors/camera/{camera_name}/image"
        self.zenoh_bridge.publish(key, image_data)
    
    def publish_depth(self, camera_name: str, depth_data: bytes):
        """
        Publish depth image.
        
        Args:
            camera_name: Camera identifier
            depth_data: Depth data (serialized)
        """
        key = f"/robot/{self.robot_id}/sensors/depth/{camera_name}/depth"
        self.zenoh_bridge.publish(key, depth_data)
    
    def start(self):
        """Start perception processing."""
        self.running = True
        print(f"[{self.robot_id}] Perception started")
    
    def stop(self):
        """Stop perception processing."""
        self.running = False
        print(f"[{self.robot_id}] Perception stopped")
