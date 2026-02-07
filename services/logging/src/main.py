"""Logging Service - MCAP-based logging with event detection."""
import os, yaml, logging, signal, sys
from pathlib import Path
from mcap_recorder import MCAPRecorder

def load_config():
    return yaml.safe_load(open(Path(__file__).parent.parent / "config" / "default.yaml"))

def main():
    config = load_config()
    logging.basicConfig(level=getattr(logging, config["logging_service"]["log_level"]))
    logger = logging.getLogger("logging")
    logger.info("Starting Logging Service")
    
    recorder = MCAPRecorder(config, zenoh_router=os.getenv("ZENOH_ROUTER", "auto"))
    
    def signal_handler(sig, frame):
        logger.info("Stopping...")
        recorder.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    recorder.start()
    signal.pause()

if __name__ == "__main__":
    main()
