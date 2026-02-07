"""
Loop closure detection using semantic landmarks.
"""

import logging
from typing import List, Dict, Optional, Tuple
import numpy as np


class LoopClosureDetector:
    """Detects loop closures using semantic landmarks."""
    
    def __init__(self, config: Dict):
        """
        Initialize loop closure detector.
        
        Args:
            config: Loop closure configuration
        """
        self.config = config
        self.logger = logging.getLogger("twin.loop_closure")
        
        self.min_distance = config["min_distance"]
        self.threshold = config["feature_matching_threshold"]
        self.use_semantic = config.get("semantic_landmarks", True)
        
        # Landmark database
        self.landmarks = []  # List of {robot_id, pose, features, timestamp}
    
    def add_landmark(self, robot_id: str, pose: dict, features: dict):
        """
        Add a semantic landmark observation.
        
        Args:
            robot_id: Robot that observed landmark
            pose: Robot pose when observed
            features: Landmark features (e.g., text detected, object type)
        """
        landmark = {
            "robot_id": robot_id,
            "pose": pose,
            "features": features,
            "timestamp": time.time()
        }
        self.landmarks.append(landmark)
    
    def detect_loop_closure(
        self,
        robot_id: str,
        current_pose: dict,
        current_features: dict
    ) -> Optional[Tuple[str, dict]]:
        """
        Detect if current observation matches a previous landmark.
        
        Args:
            robot_id: Current robot
            current_pose: Current pose
            current_features: Current features
        
        Returns:
            Tuple of (matched_robot_id, relative_pose) if loop closure detected
        """
        # Check distance to previous observations
        for landmark in self.landmarks:
            # Skip same robot's recent observations
            if landmark["robot_id"] == robot_id:
                continue
            
            # Check spatial distance
            distance = self._compute_distance(current_pose, landmark["pose"])
            if distance < self.min_distance:
                continue
            
            # Check feature similarity
            similarity = self._compute_similarity(current_features, landmark["features"])
            
            if similarity >= self.threshold:
                # Loop closure detected
                relative_pose = self._compute_relative_pose(current_pose, landmark["pose"])
                
                self.logger.info(
                    f"Loop closure: {robot_id} matches {landmark['robot_id']}, "
                    f"similarity={similarity:.2f}"
                )
                
                return landmark["robot_id"], relative_pose
        
        return None
    
    def _compute_distance(self, pose1: dict, pose2: dict) -> float:
        """Compute Euclidean distance between two poses."""
        p1 = np.array([pose1["x"], pose1["y"], pose1["z"]])
        p2 = np.array([pose2["x"], pose2["y"], pose2["z"]])
        return np.linalg.norm(p1 - p2)
    
    def _compute_similarity(self, features1: dict, features2: dict) -> float:
        """
        Compute similarity between feature sets.
        
        Args:
            features1: First feature set
            features2: Second feature set
        
        Returns:
            Similarity score (0.0 to 1.0)
        """
        # Simple implementation: check for matching semantic labels
        if not self.use_semantic:
            return 0.0
        
        # Example: Match detected text or object labels
        labels1 = set(features1.get("labels", []))
        labels2 = set(features2.get("labels", []))
        
        if not labels1 or not labels2:
            return 0.0
        
        # Jaccard similarity
        intersection = len(labels1.intersection(labels2))
        union = len(labels1.union(labels2))
        
        return intersection / union if union > 0 else 0.0
    
    def _compute_relative_pose(self, pose1: dict, pose2: dict) -> dict:
        """Compute relative pose from pose1 to pose2."""
        # Simplified - in real implementation would use full SE(3) math
        return {
            "dx": pose2["x"] - pose1["x"],
            "dy": pose2["y"] - pose1["y"],
            "dz": pose2["z"] - pose1["z"],
        }
    
    def clear_old_landmarks(self, max_age: float = 3600.0):
        """
        Remove landmarks older than max_age.
        
        Args:
            max_age: Maximum age in seconds
        """
        import time
        current_time = time.time()
        self.landmarks = [
            lm for lm in self.landmarks
            if current_time - lm["timestamp"] < max_age
        ]
