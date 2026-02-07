"""
State estimation using GTSAM factor graphs.
"""

import logging
import json
import threading
import time
from typing import Dict, List
import numpy as np

from robotics_common import ZenohBridge


class StateEstimator:
    """Factor graph-based state estimation for robot poses."""
    
    def __init__(self, config: Dict, zenoh_bridge: ZenohBridge):
        """
        Initialize state estimator.
        
        Args:
            config: State estimation configuration
            zenoh_bridge: ZenohBridge instance
        """
        self.config = config
        self.zenoh_bridge = zenoh_bridge
        self.logger = logging.getLogger("twin.state_estimator")
        
        # Robot poses in global frame
        self.robot_poses = {}  # robot_id -> pose dict
        
        # Factor graph (would use GTSAM in real implementation)
        self.graph = None
        
        # Threading
        self.running = False
        self._optimization_thread = None
        self._pose_subscriber = None
    
    def start(self):
        """Start state estimation."""
        self.logger.info("State Estimator starting")
        self.running = True
        
        # Subscribe to robot pose estimates
        def pose_callback(sample):
            try:
                # Extract robot_id from key
                key_parts = sample.key_expr.split('/')
                robot_id = key_parts[2]
                
                # Parse pose
                pose_data = json.loads(sample.payload.decode('utf-8'))
                self._update_robot_pose(robot_id, pose_data)
                
            except Exception as e:
                self.logger.error(f"Error processing pose update: {e}")
        
        self._pose_subscriber = self.zenoh_bridge.subscribe(
            "/robot/*/perception/pose",
            pose_callback
        )
        
        # Start optimization thread
        if self.config.get("use_icp", True):
            self._optimization_thread = threading.Thread(
                target=self._optimization_loop,
                daemon=True
            )
            self._optimization_thread.start()
        
        self.logger.info("State Estimator started")
    
    def _update_robot_pose(self, robot_id: str, pose_data: dict):
        """
        Update robot pose estimate.
        
        Args:
            robot_id: Robot identifier
            pose_data: Pose dictionary
        """
        self.robot_poses[robot_id] = pose_data
        
        # In real implementation with GTSAM:
        # 1. Add pose factor to graph
        # 2. Add odometry factors from IMU
        # 3. Add scan-matching factors from TSDF alignment
        # 4. Trigger optimization if enough new data
    
    def _optimization_loop(self):
        """Periodically run factor graph optimization."""
        interval = self.config.get("optimization_interval", 5.0)
        
        while self.running:
            time.sleep(interval)
            
            try:
                self._optimize_graph()
            except Exception as e:
                self.logger.error(f"Error in optimization: {e}")
    
    def _optimize_graph(self):
        """Run factor graph optimization."""
        # In real implementation with GTSAM:
        # 1. Run Levenberg-Marquardt optimization
        # 2. Update robot poses with optimized values
        # 3. Check for loop closures
        # 4. Re-optimize if loop closure detected
        
        self.logger.debug(f"Optimized graph with {len(self.robot_poses)} robots")
    
    def get_robot_poses(self) -> Dict:
        """
        Get all robot poses in global frame.
        
        Returns:
            Dictionary of robot_id -> pose
        """
        return self.robot_poses.copy()
    
    def get_robot_pose(self, robot_id: str) -> Dict:
        """Get pose for specific robot."""
        return self.robot_poses.get(robot_id)
    
    def add_loop_closure(self, robot_id_1: str, robot_id_2: str, relative_pose: dict):
        """
        Add loop closure constraint between two robot observations.
        
        Args:
            robot_id_1: First robot
            robot_id_2: Second robot
            relative_pose: Relative pose between robots
        """
        # In real implementation:
        # Add loop closure factor to GTSAM graph
        # Trigger re-optimization
        self.logger.info(f"Loop closure detected between {robot_id_1} and {robot_id_2}")
    
    def stop(self):
        """Stop state estimation."""
        self.logger.info("State Estimator stopping")
        self.running = False
        
        if self._optimization_thread:
            self._optimization_thread.join(timeout=2.0)
