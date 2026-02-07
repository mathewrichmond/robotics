"""
Core dispatcher logic for mission routing and management.
"""

import json
import logging
import time
import uuid
from typing import Dict, List, Optional

from robotics_common import create_zenoh_session, ZenohBridge
from capability_matcher import CapabilityMatcher
from mission_queue import MissionQueue


class Dispatcher:
    """Main dispatcher for capability-based mission routing."""
    
    def __init__(self, config: Dict, zenoh_router: Optional[str] = None):
        """
        Initialize dispatcher.
        
        Args:
            config: Configuration dictionary
            zenoh_router: Zenoh router address or None for auto-discovery
        """
        self.config = config
        self.logger = logging.getLogger("dispatch.dispatcher")
        
        # Initialize Zenoh
        self.zenoh_session = create_zenoh_session(router=zenoh_router, mode="peer")
        self.zenoh_bridge = ZenohBridge(self.zenoh_session)
        
        # Initialize components
        self.capability_matcher = CapabilityMatcher(self.zenoh_bridge)
        self.mission_queue = MissionQueue(config["dispatch"]["mission_queue"])
        
        # Active missions tracking
        self.active_missions = {}
        
        # Mission status tracking
        self._status_subscriber = None
        self._result_subscriber = None
    
    def start(self):
        """Start dispatcher operation."""
        self.logger.info("Dispatcher starting")
        
        # Start capability discovery
        self.capability_matcher.start_discovery()
        
        # Subscribe to mission status and results
        self._subscribe_mission_updates()
        
        self.logger.info("Dispatcher started and listening for capabilities")
    
    def _subscribe_mission_updates(self):
        """Subscribe to mission status and result topics."""
        # Subscribe to all robot mission status
        def status_callback(sample):
            try:
                status = json.loads(sample.payload.decode('utf-8'))
                self._handle_mission_status(status)
            except Exception as e:
                self.logger.error(f"Error processing mission status: {e}")
        
        def result_callback(sample):
            try:
                result = json.loads(sample.payload.decode('utf-8'))
                self._handle_mission_result(result)
            except Exception as e:
                self.logger.error(f"Error processing mission result: {e}")
        
        self._status_subscriber = self.zenoh_bridge.subscribe(
            "/robot/*/mission/status",
            status_callback
        )
        
        self._result_subscriber = self.zenoh_bridge.subscribe(
            "/robot/*/mission/result",
            result_callback
        )
    
    def _handle_mission_status(self, status: Dict):
        """Handle mission status update."""
        mission_id = status.get("mission_id")
        if mission_id in self.active_missions:
            self.active_missions[mission_id]["status"] = status
            self.logger.debug(f"Mission {mission_id}: {status.get('state')} ({status.get('progress', 0)*100:.0f}%)")
    
    def _handle_mission_result(self, result: Dict):
        """Handle mission completion result."""
        mission_id = result.get("mission_id")
        if mission_id in self.active_missions:
            self.active_missions[mission_id]["result"] = result
            self.active_missions[mission_id]["completed_at"] = time.time()
            self.logger.info(f"Mission {mission_id} completed: {result.get('result')}")
    
    def submit_mission(
        self,
        command: str,
        required_capabilities: List[str],
        preferred_capabilities: Optional[List[str]] = None,
        priority: int = 3,
        timeout: float = 300.0
    ) -> Dict:
        """
        Submit a new mission.
        
        Args:
            command: Natural language command or structured command
            required_capabilities: Required robot capabilities
            preferred_capabilities: Preferred capabilities (for ranking)
            priority: Mission priority (1 = highest, 5 = lowest)
            timeout: Mission timeout in seconds
        
        Returns:
            Mission info with mission_id and assigned robot
        """
        # Generate mission ID
        mission_id = f"m-{uuid.uuid4().hex[:8]}"
        
        # Find capable robots
        robots = self.capability_matcher.find_robots(
            requires=required_capabilities,
            prefers=preferred_capabilities or []
        )
        
        if not robots:
            self.logger.warning(f"No robots found with capabilities: {required_capabilities}")
            return {
                "mission_id": mission_id,
                "status": "failed",
                "error": f"No robots available with required capabilities: {required_capabilities}"
            }
        
        # Select best robot (first in ranked list)
        target_robot = robots[0]
        robot_id = target_robot["robot_id"]
        
        # Create mission object
        mission = {
            "mission_id": mission_id,
            "command": command,
            "required_capabilities": required_capabilities,
            "priority": priority,
            "timeout": timeout,
            "parameters": ""
        }
        
        # Send mission to robot
        self._send_mission_to_robot(robot_id, mission)
        
        # Track active mission
        self.active_missions[mission_id] = {
            "mission": mission,
            "robot_id": robot_id,
            "submitted_at": time.time(),
            "status": None,
            "result": None,
            "completed_at": None
        }
        
        self.logger.info(f"Mission {mission_id} assigned to {robot_id}: {command}")
        
        return {
            "mission_id": mission_id,
            "robot_id": robot_id,
            "status": "submitted",
            "capabilities_matched": target_robot.get("capabilities", [])
        }
    
    def _send_mission_to_robot(self, robot_id: str, mission: Dict):
        """Send mission command to robot."""
        key = f"/robot/{robot_id}/mission/command"
        value = json.dumps(mission).encode('utf-8')
        self.zenoh_bridge.publish(key, value)
    
    def get_mission_status(self, mission_id: str) -> Optional[Dict]:
        """Get status of a mission."""
        if mission_id in self.active_missions:
            mission_info = self.active_missions[mission_id]
            return {
                "mission_id": mission_id,
                "robot_id": mission_info["robot_id"],
                "command": mission_info["mission"]["command"],
                "status": mission_info.get("status"),
                "result": mission_info.get("result"),
                "submitted_at": mission_info["submitted_at"],
                "completed_at": mission_info.get("completed_at")
            }
        return None
    
    def list_active_missions(self) -> List[Dict]:
        """List all active missions."""
        return [
            {
                "mission_id": mid,
                "robot_id": info["robot_id"],
                "command": info["mission"]["command"],
                "status": info.get("status", {}).get("state", "submitted")
            }
            for mid, info in self.active_missions.items()
            if info.get("completed_at") is None
        ]
    
    def get_available_robots(self) -> List[Dict]:
        """Get list of available robots."""
        return self.capability_matcher.get_all_robots()
    
    def stop(self):
        """Stop dispatcher operation."""
        self.logger.info("Dispatcher stopping")
        self.zenoh_bridge.close()
