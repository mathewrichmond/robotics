"""
Multi-robot map merging.
"""

import logging
import json
from typing import Dict, List
import numpy as np

from robotics_common import ZenohBridge


class MapMerger:
    """Merges TSDF maps from multiple robots into global representation."""
    
    def __init__(self, config: Dict, zenoh_bridge: ZenohBridge):
        """
        Initialize map merger.
        
        Args:
            config: Map merger configuration
            zenoh_bridge: ZenohBridge instance
        """
        self.config = config
        self.zenoh_bridge = zenoh_bridge
        self.logger = logging.getLogger("twin.map_merger")
        
        self.voxel_size = config["voxel_size"]
        self.max_merge_distance = config["max_merge_distance"]
        
        # Robot map data
        self.robot_maps = {}  # robot_id -> TSDF data
        
        # Global merged map
        self.global_map = {
            "voxel_size": self.voxel_size,
            "voxels": {},  # voxel_key -> (distance, weight)
            "bounds": {"min": [0, 0, 0], "max": [0, 0, 0]}
        }
        
        self._tsdf_subscriber = None
    
    def start(self):
        """Start map merging operation."""
        self.logger.info("Map Merger starting")
        
        # Subscribe to TSDF updates from all robots
        def tsdf_callback(sample):
            try:
                # Extract robot_id from key (e.g., /robot/robot-01/perception/tsdf)
                key_parts = sample.key_expr.split('/')
                robot_id = key_parts[2]  # robot-01
                
                # Parse TSDF data
                # In real implementation, this would deserialize nvblox TSDF format
                # For now, assume JSON format
                tsdf_data = json.loads(sample.payload.decode('utf-8'))
                
                self._merge_robot_tsdf(robot_id, tsdf_data)
                
            except Exception as e:
                self.logger.error(f"Error processing TSDF update: {e}")
        
        self._tsdf_subscriber = self.zenoh_bridge.subscribe(
            "/robot/*/perception/tsdf",
            tsdf_callback
        )
        
        self.logger.info("Subscribed to TSDF updates from all robots")
    
    def _merge_robot_tsdf(self, robot_id: str, tsdf_data: dict):
        """
        Merge TSDF data from a robot into global map.
        
        Args:
            robot_id: Robot identifier
            tsdf_data: TSDF data from robot
        """
        self.robot_maps[robot_id] = tsdf_data
        
        # In real implementation, this would:
        # 1. Transform TSDF to global frame using robot pose
        # 2. Merge voxels using weighted average
        # 3. Update global map bounds
        # 4. Handle conflicts (multiple robots observing same space)
        
        self.logger.debug(f"Merged TSDF from {robot_id}")
    
    def get_merged_map(self) -> Dict:
        """
        Get the current merged global map.
        
        Returns:
            Global map dictionary
        """
        return {
            "voxel_size": self.global_map["voxel_size"],
            "num_robots": len(self.robot_maps),
            "num_voxels": len(self.global_map["voxels"]),
            "bounds": self.global_map["bounds"],
            "timestamp": logging.time.time()
        }
    
    def get_robot_map(self, robot_id: str) -> Dict:
        """Get map data from specific robot."""
        return self.robot_maps.get(robot_id)
    
    def stop(self):
        """Stop map merging operation."""
        self.logger.info("Map Merger stopping")
        if self._tsdf_subscriber:
            self.zenoh_bridge.unsubscribe("/robot/*/perception/tsdf")
