"""
Capability matching logic for routing missions to robots.
"""

import logging
import yaml
from typing import List, Dict
from robotics_common import ZenohBridge


class CapabilityMatcher:
    """Matches mission requirements to robot capabilities."""
    
    def __init__(self, zenoh_bridge: ZenohBridge):
        """
        Initialize capability matcher.
        
        Args:
            zenoh_bridge: ZenohBridge instance
        """
        self.zenoh_bridge = zenoh_bridge
        self.logger = logging.getLogger("dispatch.capability_matcher")
        self.robots = {}
        self._capability_subscriber = None
    
    def start_discovery(self):
        """Start discovering robot capabilities."""
        def capability_callback(sample):
            try:
                # Parse capability registration
                capability_data = yaml.safe_load(sample.payload.decode('utf-8'))
                robot_id = capability_data.get("robot_id")
                
                if robot_id:
                    self.robots[robot_id] = capability_data
                    self.logger.info(
                        f"Robot registered: {robot_id} with capabilities: "
                        f"{capability_data.get('capabilities', [])}"
                    )
            except Exception as e:
                self.logger.error(f"Error processing capability registration: {e}")
        
        # Subscribe to capability registrations
        self._capability_subscriber = self.zenoh_bridge.subscribe(
            "/capabilities/robot/*",
            capability_callback
        )
        
        self.logger.info("Started capability discovery on /capabilities/robot/*")
    
    def find_robots(
        self,
        requires: List[str],
        prefers: List[str] = None
    ) -> List[Dict]:
        """
        Find robots matching required capabilities.
        
        Args:
            requires: Required capabilities
            prefers: Preferred capabilities (for ranking)
        
        Returns:
            List of robots sorted by preference
        """
        prefers = prefers or []
        
        # Filter robots with all required capabilities
        capable_robots = []
        for robot_id, robot_data in self.robots.items():
            robot_caps = set(robot_data.get("capabilities", []))
            required_caps = set(requires)
            
            if required_caps.issubset(robot_caps):
                capable_robots.append(robot_data)
        
        if not capable_robots:
            return []
        
        # Rank by preferred capabilities
        if prefers:
            def preference_score(robot_data):
                robot_caps = set(robot_data.get("capabilities", []))
                preferred_caps = set(prefers)
                return len(robot_caps.intersection(preferred_caps))
            
            capable_robots.sort(key=preference_score, reverse=True)
        
        return capable_robots
    
    def get_robot(self, robot_id: str) -> Dict:
        """Get robot data by ID."""
        return self.robots.get(robot_id)
    
    def get_all_robots(self) -> List[Dict]:
        """Get all registered robots."""
        return list(self.robots.values())
    
    def get_robots_with_capability(self, capability: str) -> List[Dict]:
        """Get all robots with a specific capability."""
        return [
            robot_data
            for robot_data in self.robots.values()
            if capability in robot_data.get("capabilities", [])
        ]
