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
        
        Handles nvblox TSDF format with voxel blocks:
        1. Deserialize voxel block data
        2. Transform to global frame using robot pose
        3. Merge voxels using weighted average
        4. Update global map bounds
        
        Args:
            robot_id: Robot identifier
            tsdf_data: TSDF data from robot (TSDFUpdate message format)
        """
        try:
            # Store raw robot data
            self.robot_maps[robot_id] = tsdf_data
            
            # Extract TSDF parameters
            voxel_size = tsdf_data.get("voxel_size", 0.05)
            block_size = tsdf_data.get("block_size", 8)
            num_blocks = tsdf_data.get("num_blocks", 0)
            
            if num_blocks == 0:
                return
            
            # Extract block indices
            block_indices_x = tsdf_data.get("block_indices_x", [])
            block_indices_y = tsdf_data.get("block_indices_y", [])
            block_indices_z = tsdf_data.get("block_indices_z", [])
            
            # Deserialize voxel data
            voxel_data = tsdf_data.get("voxel_data", b"")
            compression = tsdf_data.get("compression", "none")
            
            # Decompress if needed
            if compression == "zstd":
                import zstandard as zstd
                dctx = zstd.ZstdDecompressor()
                voxel_data = dctx.decompress(voxel_data)
            elif compression == "lz4":
                import lz4.frame
                voxel_data = lz4.frame.decompress(voxel_data)
            
            # Parse voxel data (format: float32 distance, float32 weight per voxel)
            voxels_per_block = block_size ** 3
            bytes_per_voxel = 8  # 2 * float32
            
            # TODO: Get robot pose from state estimator to transform to global frame
            # For now, assume robot is at origin with identity rotation
            robot_pose = np.eye(4)  # 4x4 homogeneous transform
            
            # Process each block
            for block_idx in range(num_blocks):
                block_x = block_indices_x[block_idx]
                block_y = block_indices_y[block_idx]
                block_z = block_indices_z[block_idx]
                
                # Extract voxel data for this block
                block_start = block_idx * voxels_per_block * bytes_per_voxel
                block_end = block_start + voxels_per_block * bytes_per_voxel
                block_data = voxel_data[block_start:block_end]
                
                # Parse voxel values
                voxel_values = np.frombuffer(block_data, dtype=np.float32)
                voxel_values = voxel_values.reshape(voxels_per_block, 2)  # [N, 2] (distance, weight)
                
                # Merge voxels in this block
                self._merge_voxel_block(
                    block_x, block_y, block_z,
                    block_size, voxel_size,
                    voxel_values, robot_pose
                )
            
            self.logger.debug(
                f"Merged {num_blocks} blocks from {robot_id} "
                f"({num_blocks * voxels_per_block} voxels)"
            )
            
        except Exception as e:
            self.logger.error(f"Error merging TSDF from {robot_id}: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
    
    def _merge_voxel_block(
        self,
        block_x: int, block_y: int, block_z: int,
        block_size: int, voxel_size: float,
        voxel_values: np.ndarray,
        robot_pose: np.ndarray
    ):
        """
        Merge a voxel block into the global map.
        
        Args:
            block_x, block_y, block_z: Block indices
            block_size: Number of voxels per block dimension
            voxel_size: Size of each voxel in meters
            voxel_values: Array of [distance, weight] pairs for each voxel
            robot_pose: 4x4 homogeneous transform from robot to global frame
        """
        # Calculate block origin in robot frame
        block_origin_robot = np.array([
            block_x * block_size * voxel_size,
            block_y * block_size * voxel_size,
            block_z * block_size * voxel_size
        ])
        
        # Transform block origin to global frame
        block_origin_global = robot_pose[:3, :3] @ block_origin_robot + robot_pose[:3, 3]
        
        # Iterate through voxels in the block
        voxel_idx = 0
        for iz in range(block_size):
            for iy in range(block_size):
                for ix in range(block_size):
                    distance, weight = voxel_values[voxel_idx]
                    
                    # Skip invalid voxels
                    if weight <= 0:
                        voxel_idx += 1
                        continue
                    
                    # Calculate voxel position in global frame
                    voxel_offset = np.array([ix, iy, iz]) * voxel_size
                    voxel_pos_robot = block_origin_robot + voxel_offset
                    voxel_pos_global = robot_pose[:3, :3] @ voxel_pos_robot + robot_pose[:3, 3]
                    
                    # Quantize to voxel grid
                    voxel_key = tuple(np.round(voxel_pos_global / self.voxel_size).astype(int))
                    
                    # Merge with existing voxel (weighted average)
                    if voxel_key in self.global_map["voxels"]:
                        existing_distance, existing_weight = self.global_map["voxels"][voxel_key]
                        
                        # Weighted average
                        total_weight = existing_weight + weight
                        merged_distance = (
                            existing_distance * existing_weight + distance * weight
                        ) / total_weight
                        
                        self.global_map["voxels"][voxel_key] = (merged_distance, total_weight)
                    else:
                        self.global_map["voxels"][voxel_key] = (distance, weight)
                    
                    # Update bounds
                    self._update_bounds(voxel_pos_global)
                    
                    voxel_idx += 1
    
    def _update_bounds(self, position: np.ndarray):
        """Update global map bounds to include position."""
        bounds = self.global_map["bounds"]
        
        for i in range(3):
            if position[i] < bounds["min"][i]:
                bounds["min"][i] = position[i]
            if position[i] > bounds["max"][i]:
                bounds["max"][i] = position[i]
    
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
