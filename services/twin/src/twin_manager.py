"""
Twin manager - Orchestrates all digital twin components.
"""

import logging
import threading
import time
from typing import Dict, Optional

from robotics_common import create_zenoh_session, ZenohBridge
from usd_manager import USDManager
from map_merger import MapMerger
from state_estimator import StateEstimator


class TwinManager:
    """Manages the digital twin operation."""
    
    def __init__(self, config: Dict, zenoh_router: Optional[str] = None):
        """
        Initialize twin manager.
        
        Args:
            config: Configuration dictionary
            zenoh_router: Zenoh router address or None for auto-discovery
        """
        self.config = config
        self.logger = logging.getLogger("twin.manager")
        
        # Initialize Zenoh
        self.zenoh_session = create_zenoh_session(router=zenoh_router, mode="peer")
        self.zenoh_bridge = ZenohBridge(self.zenoh_session)
        
        # Initialize components
        self.usd_manager = USDManager(config["twin"]["usd"])
        self.map_merger = MapMerger(
            config["twin"]["map_merger"],
            self.zenoh_bridge
        )
        self.state_estimator = StateEstimator(
            config["twin"]["state_estimation"],
            self.zenoh_bridge
        )
        
        # Threading
        self.running = False
        self._publish_thread = None
    
    def start(self):
        """Start twin manager operation."""
        self.logger.info("Twin Manager starting")
        self.running = True
        
        # Load or initialize USD stage
        self.usd_manager.load_or_create_stage()
        
        # Start map merger (subscribes to TSDF updates)
        self.map_merger.start()
        
        # Start state estimator
        if self.config["twin"]["state_estimation"]["enabled"]:
            self.state_estimator.start()
        
        # Start publishing thread
        self._publish_thread = threading.Thread(target=self._publish_loop, daemon=True)
        self._publish_thread.start()
        
        self.logger.info("Twin Manager started")
    
    def _publish_loop(self):
        """Continuously publish global map and robot poses."""
        publish_config = self.config["twin"]["publishing"]
        
        global_map_interval = 1.0 / publish_config["global_map_rate"]
        robot_poses_interval = 1.0 / publish_config["robot_poses_rate"]
        
        last_map_publish = 0
        last_poses_publish = 0
        
        while self.running:
            current_time = time.time()
            
            # Publish global map
            if current_time - last_map_publish >= global_map_interval:
                self._publish_global_map()
                last_map_publish = current_time
            
            # Publish robot poses
            if current_time - last_poses_publish >= robot_poses_interval:
                self._publish_robot_poses()
                last_poses_publish = current_time
            
            time.sleep(0.01)  # 100 Hz loop
    
    def _publish_global_map(self):
        """Publish the merged global map."""
        try:
            # Get merged map from map_merger
            global_map = self.map_merger.get_merged_map()
            
            if global_map:
                # Publish to Zenoh
                import json
                key = "/twin/global_map"
                value = json.dumps(global_map).encode('utf-8')
                self.zenoh_bridge.publish(key, value)
        except Exception as e:
            self.logger.error(f"Error publishing global map: {e}")
    
    def _publish_robot_poses(self):
        """Publish all robot poses in global frame."""
        try:
            # Get optimized poses from state estimator
            robot_poses = self.state_estimator.get_robot_poses()
            
            if robot_poses:
                import json
                key = "/twin/robot_poses"
                value = json.dumps(robot_poses).encode('utf-8')
                self.zenoh_bridge.publish(key, value)
        except Exception as e:
            self.logger.error(f"Error publishing robot poses: {e}")
    
    def stop(self):
        """Stop twin manager operation."""
        self.logger.info("Twin Manager stopping")
        self.running = False
        
        # Wait for publish thread
        if self._publish_thread:
            self._publish_thread.join(timeout=2.0)
        
        # Save USD stage
        self.usd_manager.save_stage()
        
        # Stop components
        self.map_merger.stop()
        self.state_estimator.stop()
        
        # Close Zenoh
        self.zenoh_bridge.close()
        
        self.logger.info("Twin Manager stopped")
