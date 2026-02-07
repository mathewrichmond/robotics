"""
Active learning monitor - triggers training on novel/high-entropy events.
"""

import logging
import json
import threading
import time
from typing import Dict, Optional

from robotics_common import create_zenoh_session, ZenohBridge


class ActiveLearningMonitor:
    """Monitors for active learning events and triggers training."""
    
    def __init__(self, config: Dict, zenoh_router: Optional[str], trainer):
        """
        Initialize active learning monitor.
        
        Args:
            config: Configuration dictionary
            zenoh_router: Zenoh router address
            trainer: Trainer instance
        """
        self.config = config["training"]["active_learning"]
        self.trainer = trainer
        self.logger = logging.getLogger("training.active_learning")
        
        # Initialize Zenoh
        self.zenoh_session = create_zenoh_session(router=zenoh_router, mode="peer")
        self.zenoh_bridge = ZenohBridge(self.zenoh_session)
        
        # Event tracking
        self.recent_events = []
        self.last_training_trigger = 0
        
        # Threading
        self.running = False
        self._monitor_thread = None
        self._event_subscriber = None
    
    def start(self):
        """Start active learning monitoring."""
        self.logger.info("Active Learning Monitor starting")
        self.running = True
        
        # Subscribe to logging events
        def event_callback(sample):
            try:
                event = json.loads(sample.payload.decode('utf-8'))
                self._handle_event(event)
            except Exception as e:
                self.logger.error(f"Error processing logging event: {e}")
        
        self._event_subscriber = self.zenoh_bridge.subscribe(
            "/logging/events",
            event_callback
        )
        
        # Start monitoring thread
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self._monitor_thread.start()
        
        self.logger.info("Active Learning Monitor started")
    
    def _handle_event(self, event: Dict):
        """
        Handle a logging event.
        
        Args:
            event: Event dictionary with type, priority, robot_id, etc.
        """
        event_type = event.get("event_type")
        priority = event.get("priority", 0.0)
        
        self.logger.debug(f"Received event: {event_type} (priority={priority})")
        
        # Check if event meets thresholds
        if event_type == "high_entropy" and priority >= self.config["entropy_threshold"]:
            self.recent_events.append(event)
            self.logger.info(f"High entropy event detected: {event.get('robot_id')}")
        
        elif event_type == "novel_geometry" and priority >= self.config["novelty_threshold"]:
            self.recent_events.append(event)
            self.logger.info(f"Novel geometry detected: {event.get('robot_id')}")
    
    def _monitor_loop(self):
        """Monitor for training triggers."""
        while self.running:
            time.sleep(10)  # Check every 10 seconds
            
            # Check if we should trigger training
            if self._should_trigger_training():
                self._trigger_training()
    
    def _should_trigger_training(self) -> bool:
        """Determine if training should be triggered."""
        # Check minimum interval
        current_time = time.time()
        min_interval = self.config["min_interval_seconds"]
        
        if current_time - self.last_training_trigger < min_interval:
            return False
        
        # Check minimum samples
        min_samples = self.config["min_samples"]
        if len(self.recent_events) < min_samples:
            return False
        
        # Check auto_start setting
        if not self.config.get("auto_start_training", False):
            self.logger.info(
                f"Auto-start disabled. {len(self.recent_events)} events queued. "
                "Trigger training manually if desired."
            )
            return False
        
        return True
    
    def _trigger_training(self):
        """Trigger a training run."""
        self.logger.info(
            f"Triggering training with {len(self.recent_events)} novel events"
        )
        
        self.last_training_trigger = time.time()
        
        # Clear recent events
        self.recent_events.clear()
        
        # Start training in separate thread
        training_thread = threading.Thread(
            target=self.trainer.train,
            daemon=True
        )
        training_thread.start()
    
    def stop(self):
        """Stop active learning monitoring."""
        self.logger.info("Active Learning Monitor stopping")
        self.running = False
        
        if self._monitor_thread:
            self._monitor_thread.join(timeout=2.0)
        
        self.zenoh_bridge.close()
