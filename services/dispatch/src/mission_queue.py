"""
Mission queue management with priority handling.
"""

import logging
import heapq
from typing import Dict, List, Optional
from dataclasses import dataclass, field
import time


@dataclass(order=True)
class QueuedMission:
    """Mission in the queue with priority."""
    priority: int
    submission_time: float
    mission: Dict = field(compare=False)


class MissionQueue:
    """Priority queue for managing missions."""
    
    def __init__(self, config: Dict):
        """
        Initialize mission queue.
        
        Args:
            config: Queue configuration
        """
        self.config = config
        self.logger = logging.getLogger("dispatch.mission_queue")
        
        self.max_concurrent = config.get("max_concurrent", 10)
        self.priority_levels = config.get("priority_levels", 5)
        
        # Priority queue (heap)
        self._queue = []
        
        # Active missions
        self._active = {}
    
    def enqueue(self, mission: Dict, priority: int = 3) -> bool:
        """
        Add mission to queue.
        
        Args:
            mission: Mission dictionary
            priority: Priority level (1 = highest, 5 = lowest)
        
        Returns:
            True if enqueued successfully
        """
        mission_id = mission.get("mission_id")
        
        # Check if already in queue or active
        if mission_id in self._active:
            self.logger.warning(f"Mission {mission_id} already active")
            return False
        
        # Validate priority
        if priority < 1 or priority > self.priority_levels:
            priority = 3  # Default to medium priority
        
        # Add to queue
        queued_mission = QueuedMission(
            priority=priority,
            submission_time=time.time(),
            mission=mission
        )
        heapq.heappush(self._queue, queued_mission)
        
        self.logger.debug(f"Mission {mission_id} enqueued with priority {priority}")
        return True
    
    def dequeue(self) -> Optional[Dict]:
        """
        Get next mission from queue.
        
        Returns:
            Mission dictionary or None if queue empty
        """
        if not self._queue:
            return None
        
        queued_mission = heapq.heappop(self._queue)
        mission = queued_mission.mission
        mission_id = mission.get("mission_id")
        
        # Move to active
        self._active[mission_id] = mission
        
        return mission
    
    def mark_complete(self, mission_id: str):
        """Mark mission as complete."""
        if mission_id in self._active:
            del self._active[mission_id]
            self.logger.debug(f"Mission {mission_id} marked complete")
    
    def can_accept_mission(self) -> bool:
        """Check if queue can accept new missions."""
        return len(self._active) < self.max_concurrent
    
    def get_queue_size(self) -> int:
        """Get number of missions in queue."""
        return len(self._queue)
    
    def get_active_count(self) -> int:
        """Get number of active missions."""
        return len(self._active)
