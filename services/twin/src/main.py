"""
Digital Twin Service - Multi-robot map merging and state estimation.
"""

import os
import yaml
import logging
import signal
import sys
from pathlib import Path

from twin_manager import TwinManager


def load_config():
    """Load configuration from file."""
    config_path = Path(__file__).parent.parent / "config" / "default.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def setup_logging(config):
    """Setup logging configuration."""
    log_level = getattr(logging, config["twin"]["log_level"])
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


def main():
    """Main entry point for twin service."""
    # Load configuration
    config = load_config()
    setup_logging(config)
    
    logger = logging.getLogger("twin")
    logger.info("Starting Digital Twin Service")
    
    # Get Zenoh router from environment or config
    zenoh_router = os.getenv("ZENOH_ROUTER", "auto")
    
    # Create twin manager
    twin_manager = TwinManager(config, zenoh_router=zenoh_router)
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Received shutdown signal")
        twin_manager.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start twin manager
    twin_manager.start()
    
    logger.info("Digital Twin Service running. Press Ctrl+C to stop.")
    
    # Keep running
    signal.pause()


if __name__ == "__main__":
    main()
