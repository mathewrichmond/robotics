"""
Dispatch Service - System-level mission dispatcher with capability-based routing.
"""

import os
import yaml
import logging
from pathlib import Path

from dispatcher import Dispatcher
from api import create_app


def load_config():
    """Load configuration from file."""
    config_path = Path(__file__).parent.parent / "config" / "default.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def setup_logging(config):
    """Setup logging configuration."""
    log_level = getattr(logging, config["dispatch"]["log_level"])
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )


def main():
    """Main entry point for dispatch service."""
    # Load configuration
    config = load_config()
    setup_logging(config)
    
    logger = logging.getLogger("dispatch")
    logger.info("Starting Dispatch Service")
    
    # Get Zenoh router from environment or config
    zenoh_router = os.getenv("ZENOH_ROUTER", "auto")
    
    # Create dispatcher
    dispatcher = Dispatcher(config, zenoh_router=zenoh_router)
    dispatcher.start()
    
    # Create and run Flask API
    api_config = config["dispatch"]["rest_api"]
    app = create_app(dispatcher, api_config)
    
    logger.info(f"Starting REST API on {api_config['host']}:{api_config['port']}")
    app.run(
        host=api_config["host"],
        port=api_config["port"],
        debug=False
    )


if __name__ == "__main__":
    main()
