"""Visualization Service - Web dashboard."""
import os, logging
from flask import Flask, render_template
from robotics_common import create_zenoh_session, ZenohBridge

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("visualization")

app = Flask(__name__)
zenoh_session = create_zenoh_session(router=os.getenv("ZENOH_ROUTER", "auto"), mode="peer")
bridge = ZenohBridge(zenoh_session)

@app.route("/")
def index():
    return "Robotics Visualization Dashboard"

@app.route("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    logger.info("Starting visualization server on port 8080")
    app.run(host="0.0.0.0", port=8080)
