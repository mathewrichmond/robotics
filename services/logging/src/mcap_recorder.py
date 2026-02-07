"""MCAP recording with event detection."""
import logging, json, time
from pathlib import Path
from robotics_common import create_zenoh_session, ZenohBridge

class MCAPRecorder:
    def __init__(self, config, zenoh_router=None):
        self.config = config["logging_service"]
        self.logger = logging.getLogger("logging.recorder")
        self.output_path = Path(self.config["mcap"]["output_path"])
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        self.zenoh_session = create_zenoh_session(router=zenoh_router, mode="peer")
        self.zenoh_bridge = ZenohBridge(self.zenoh_session)
        
        self.current_file = None
        self.message_count = 0
    
    def start(self):
        self.logger.info("MCAP Recorder starting")
        
        # Open MCAP file
        filename = f"robot_log_{int(time.time())}.mcap"
        self.current_file = self.output_path / filename
        self.logger.info(f"Recording to {self.current_file}")
        
        # Subscribe to topics
        for pattern in self.config["topics"]["patterns"]:
            self.zenoh_bridge.subscribe(pattern, self._record_message)
        
        self.logger.info("Recording started")
    
    def _record_message(self, sample):
        # In real implementation: write to MCAP
        self.message_count += 1
        if self.message_count % 1000 == 0:
            self.logger.debug(f"Recorded {self.message_count} messages")
    
    def stop(self):
        self.logger.info(f"Stopping. Recorded {self.message_count} messages")
        self.zenoh_bridge.close()
