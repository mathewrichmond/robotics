"""Simulation Service - Isaac Sim integration."""
import os, logging
from robotics_common import create_zenoh_session, ZenohBridge

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("simulation")
logger.info("Simulation Service started")

zenoh_session = create_zenoh_session(router=os.getenv("ZENOH_ROUTER", "auto"), mode="peer")
bridge = ZenohBridge(zenoh_session)

# Publish synthetic sensor data to /robot/sim-01/sensors/*
logger.info("Simulated robot 'sim-01' publishing data")

import signal
signal.pause()
