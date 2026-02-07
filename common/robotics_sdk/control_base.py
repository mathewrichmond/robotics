"""
Base class for control implementations.
"""

from typing import Any, Dict, Callable
import json


class ControlBase:
    """Base class for control implementations."""
    
    def __init__(self, robot_id: str, zenoh_bridge=None):
        """
        Initialize control base.
        
        Args:
            robot_id: Unique robot identifier
            zenoh_bridge: ZenohBridge instance (if None, creates new session)
        """
        self.robot_id = robot_id
        self.running = False
        self._mission_callback = None
        
        if zenoh_bridge is None:
            from robotics_common import create_zenoh_session, ZenohBridge
            session = create_zenoh_session()
            self.zenoh_bridge = ZenohBridge(session)
        else:
            self.zenoh_bridge = zenoh_bridge
    
    def subscribe_missions(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Subscribe to incoming missions.
        
        Args:
            callback: Function to call when mission is received
        """
        self._mission_callback = callback
        
        def zenoh_callback(sample):
            mission = json.loads(sample.payload.decode('utf-8'))
            if self._mission_callback:
                self._mission_callback(mission)
        
        key = f"/robot/{self.robot_id}/mission/command"
        self.zenoh_bridge.subscribe(key, zenoh_callback)
        print(f"[{self.robot_id}] Subscribed to missions on {key}")
    
    def publish_mission_status(self, mission_id: str, state: str, progress: float, current_action: str = ""):
        """
        Publish mission status.
        
        Args:
            mission_id: Mission identifier
            state: Mission state ("pending", "in_progress", "completed", "failed")
            progress: Progress from 0.0 to 1.0
            current_action: Description of current action
        """
        status = {
            "mission_id": mission_id,
            "state": state,
            "progress": progress,
            "current_action": current_action,
        }
        
        key = f"/robot/{self.robot_id}/mission/status"
        value = json.dumps(status).encode('utf-8')
        self.zenoh_bridge.publish(key, value)
    
    def publish_mission_result(self, mission_id: str, result: str, confidence: float = 1.0):
        """
        Publish mission result.
        
        Args:
            mission_id: Mission identifier
            result: Result description
            confidence: Confidence score (0.0 to 1.0)
        """
        result_data = {
            "mission_id": mission_id,
            "result": result,
            "confidence": confidence,
        }
        
        key = f"/robot/{self.robot_id}/mission/result"
        value = json.dumps(result_data).encode('utf-8')
        self.zenoh_bridge.publish(key, value)
    
    def publish_subsystem_command(self, subsystem: str, command: Dict[str, Any]):
        """
        Publish command to a subsystem.
        
        Args:
            subsystem: Subsystem name (e.g., "pan_tilt", "base", "gripper")
            command: Command dictionary
        """
        key = f"/robot/{self.robot_id}/subsystem/{subsystem}/goal"
        value = json.dumps(command).encode('utf-8')
        self.zenoh_bridge.publish(key, value)
    
    def start(self):
        """Start control processing."""
        self.running = True
        print(f"[{self.robot_id}] Control started")
    
    def stop(self):
        """Stop control processing."""
        self.running = False
        print(f"[{self.robot_id}] Control stopped")
