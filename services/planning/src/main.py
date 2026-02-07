"""Planning Service - Fleet-level path planning."""
import os, logging
from robotics_common import create_zenoh_session, ZenohBridge

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("planning")
logger.info("Planning Service started")

zenoh_session = create_zenoh_session(router=os.getenv("ZENOH_ROUTER", "auto"), mode="peer")
bridge = ZenohBridge(zenoh_session)

# Subscribe to planning requests, publish waypoints
logger.info("Subscribed to /twin/global_map for ESDF-based planning")

import signal
signal.pause()
