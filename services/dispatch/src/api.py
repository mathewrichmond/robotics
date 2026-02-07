"""
REST API for dispatch service.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import logging


def create_app(dispatcher, config):
    """
    Create Flask application for dispatch API.
    
    Args:
        dispatcher: Dispatcher instance
        config: API configuration
    
    Returns:
        Flask app
    """
    app = Flask(__name__)
    
    if config.get("cors_enabled", True):
        CORS(app)
    
    logger = logging.getLogger("dispatch.api")
    
    @app.route("/health", methods=["GET"])
    def health():
        """Health check endpoint."""
        return jsonify({"status": "healthy"}), 200
    
    @app.route("/robots", methods=["GET"])
    def list_robots():
        """List all available robots."""
        try:
            robots = dispatcher.get_available_robots()
            return jsonify({"robots": robots}), 200
        except Exception as e:
            logger.error(f"Error listing robots: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route("/robots/<robot_id>", methods=["GET"])
    def get_robot(robot_id):
        """Get specific robot details."""
        try:
            robot = dispatcher.capability_matcher.get_robot(robot_id)
            if robot:
                return jsonify(robot), 200
            else:
                return jsonify({"error": "Robot not found"}), 404
        except Exception as e:
            logger.error(f"Error getting robot: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route("/missions", methods=["POST"])
    def submit_mission():
        """Submit a new mission."""
        try:
            data = request.json
            
            # Validate required fields
            if "command" not in data:
                return jsonify({"error": "Missing 'command' field"}), 400
            
            # Submit mission
            result = dispatcher.submit_mission(
                command=data["command"],
                required_capabilities=data.get("required_capabilities", []),
                preferred_capabilities=data.get("preferred_capabilities"),
                priority=data.get("priority", 3),
                timeout=data.get("timeout", 300.0)
            )
            
            if result.get("status") == "failed":
                return jsonify(result), 400
            
            return jsonify(result), 201
        except Exception as e:
            logger.error(f"Error submitting mission: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route("/missions", methods=["GET"])
    def list_missions():
        """List active missions."""
        try:
            missions = dispatcher.list_active_missions()
            return jsonify({"missions": missions}), 200
        except Exception as e:
            logger.error(f"Error listing missions: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route("/missions/<mission_id>", methods=["GET"])
    def get_mission_status(mission_id):
        """Get mission status."""
        try:
            status = dispatcher.get_mission_status(mission_id)
            if status:
                return jsonify(status), 200
            else:
                return jsonify({"error": "Mission not found"}), 404
        except Exception as e:
            logger.error(f"Error getting mission status: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route("/capabilities/<capability>", methods=["GET"])
    def robots_with_capability(capability):
        """Get robots with specific capability."""
        try:
            robots = dispatcher.capability_matcher.get_robots_with_capability(capability)
            return jsonify({"robots": robots, "count": len(robots)}), 200
        except Exception as e:
            logger.error(f"Error querying capability: {e}")
            return jsonify({"error": str(e)}), 500
    
    return app
