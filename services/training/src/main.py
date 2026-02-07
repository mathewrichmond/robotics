"""
Training Service - VLA training pipeline with active learning.
"""

import os
import yaml
import logging
import signal
import sys
from pathlib import Path

from trainer import Trainer
from active_learning import ActiveLearningMonitor


def load_config():
    """Load configuration from file."""
    config_path = Path(__file__).parent.parent / "config" / "default.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def setup_logging(config):
    """Setup logging configuration."""
    log_level = getattr(logging, config["training"]["log_level"])
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


def main():
    """Main entry point for training service."""
    # Load configuration
    config = load_config()
    setup_logging(config)
    
    logger = logging.getLogger("training")
    logger.info("Starting Training Service")
    
    # Get Zenoh router from environment
    zenoh_router = os.getenv("ZENOH_ROUTER", "auto")
    
    # Create trainer
    trainer = Trainer(config, zenoh_router=zenoh_router)
    
    # Create active learning monitor if enabled
    active_learning = None
    if config["training"]["active_learning"]["enabled"]:
        active_learning = ActiveLearningMonitor(
            config,
            zenoh_router=zenoh_router,
            trainer=trainer
        )
        active_learning.start()
    
    # Setup signal handlers
    def signal_handler(sig, frame):
        logger.info("Received shutdown signal")
        if active_learning:
            active_learning.stop()
        trainer.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("Training Service running. Waiting for training triggers...")
    
    # Keep running
    signal.pause()


if __name__ == "__main__":
    main()
