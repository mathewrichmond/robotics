"""
Zenoh communication bridge utilities.
"""

from typing import Optional, Callable, Any
import zenoh


class ZenohBridge:
    """Bridge for ROS2-Zenoh communication."""
    
    def __init__(self, session: zenoh.Session):
        """
        Initialize Zenoh bridge.
        
        Args:
            session: Zenoh session
        """
        self.session = session
        self._subscribers = {}
    
    def publish(self, key: str, value: bytes):
        """
        Publish data to a Zenoh key.
        
        Args:
            key: Zenoh key expression (e.g., "/robot/robot-01/sensors/camera/left/image")
            value: Data to publish (bytes)
        """
        self.session.put(key, value)
    
    def subscribe(self, key_expr: str, callback: Callable[[zenoh.Sample], None]):
        """
        Subscribe to a Zenoh key expression.
        
        Args:
            key_expr: Key expression to subscribe to (supports wildcards)
            callback: Function to call when data is received
        """
        sub = self.session.declare_subscriber(key_expr, callback)
        self._subscribers[key_expr] = sub
        return sub
    
    def unsubscribe(self, key_expr: str):
        """
        Unsubscribe from a key expression.
        
        Args:
            key_expr: Key expression to unsubscribe from
        """
        if key_expr in self._subscribers:
            self._subscribers[key_expr].undeclare()
            del self._subscribers[key_expr]
    
    def query(self, selector: str) -> list:
        """
        Query for data matching a selector.
        
        Args:
            selector: Selector expression
        
        Returns:
            List of replies
        """
        replies = self.session.get(selector)
        return list(replies)
    
    def close(self):
        """Close all subscriptions and the session."""
        for sub in self._subscribers.values():
            sub.undeclare()
        self._subscribers.clear()


def create_zenoh_session(
    router: Optional[str] = None,
    mode: str = "peer"
) -> zenoh.Session:
    """
    Create a Zenoh session.
    
    Args:
        router: Router address (e.g., "tcp/192.168.1.1:7447") or None for auto-discovery
        mode: Zenoh mode ("peer", "client", or "router")
    
    Returns:
        Zenoh session
    """
    config = zenoh.Config()
    
    if router and router != "auto":
        config.insert_json5(zenoh.config.CONNECT_KEY, f'["{router}"]')
    
    config.insert_json5(zenoh.config.MODE_KEY, f'"{mode}"')
    
    # Enable multicast scouting for auto-discovery
    if not router or router == "auto":
        config.insert_json5(
            zenoh.config.SCOUTING_MULTICAST_ENABLED_KEY,
            "true"
        )
    
    return zenoh.open(config)


# ============================================================================
# ROS 2 Bridge Helpers
# ============================================================================

def serialize_ros2_message(msg: Any) -> bytes:
    """
    Serialize a ROS 2 message to bytes for Zenoh transport.
    
    Args:
        msg: ROS 2 message object
    
    Returns:
        Serialized message bytes
    """
    # Use ROS 2 CDR serialization
    try:
        from rclpy.serialization import serialize_message
        return serialize_message(msg)
    except ImportError:
        # Fallback: If rclpy not available, return empty bytes
        # This allows the module to be imported in non-ROS 2 environments
        raise RuntimeError("rclpy not available for ROS 2 message serialization")


def deserialize_ros2_message(data: bytes, msg_type: type) -> Any:
    """
    Deserialize bytes to a ROS 2 message.
    
    Args:
        data: Serialized message bytes
        msg_type: ROS 2 message type class
    
    Returns:
        Deserialized ROS 2 message object
    """
    try:
        from rclpy.serialization import deserialize_message
        return deserialize_message(data, msg_type)
    except ImportError:
        raise RuntimeError("rclpy not available for ROS 2 message deserialization")


class ROS2ZenohBridge:
    """
    Bridge between ROS 2 and Zenoh for seamless topic bridging.
    
    Handles ROS 2 message serialization/deserialization and topic mapping.
    """
    
    def __init__(self, zenoh_session: zenoh.Session, ros2_node: Optional[Any] = None):
        """
        Initialize ROS 2 to Zenoh bridge.
        
        Args:
            zenoh_session: Zenoh session for communication
            ros2_node: ROS 2 node (rclpy.node.Node) for subscriptions/publications
        """
        self.zenoh_session = zenoh_session
        self.ros2_node = ros2_node
        self.zenoh_bridge = ZenohBridge(zenoh_session)
        
        # Track active bridges
        self._ros2_to_zenoh_bridges = {}  # ros2_topic -> (subscription, zenoh_key)
        self._zenoh_to_ros2_bridges = {}  # zenoh_key -> (zenoh_sub, publisher)
    
    def bridge_ros2_to_zenoh(
        self,
        ros2_topic: str,
        zenoh_key: str,
        msg_type: type,
        qos_profile: Optional[Any] = None
    ):
        """
        Bridge a ROS 2 topic to Zenoh.
        
        Creates a ROS 2 subscription that forwards messages to Zenoh.
        
        Args:
            ros2_topic: ROS 2 topic name (e.g., "/camera/image")
            zenoh_key: Zenoh key expression (e.g., "/robot/robot-01/sensors/camera/image")
            msg_type: ROS 2 message type class
            qos_profile: ROS 2 QoS profile (defaults to default QoS)
        """
        if self.ros2_node is None:
            raise RuntimeError("ROS 2 node required for ROS2→Zenoh bridging")
        
        def callback(msg):
            # Serialize ROS 2 message
            data = serialize_ros2_message(msg)
            # Publish to Zenoh
            self.zenoh_bridge.publish(zenoh_key, data)
        
        # Create ROS 2 subscription
        if qos_profile is None:
            from rclpy.qos import QoSProfile
            qos_profile = QoSProfile(depth=10)
        
        subscription = self.ros2_node.create_subscription(
            msg_type,
            ros2_topic,
            callback,
            qos_profile
        )
        
        self._ros2_to_zenoh_bridges[ros2_topic] = (subscription, zenoh_key)
        print(f"[Bridge] ROS2→Zenoh: {ros2_topic} → {zenoh_key}")
    
    def bridge_zenoh_to_ros2(
        self,
        zenoh_key: str,
        ros2_topic: str,
        msg_type: type,
        qos_profile: Optional[Any] = None
    ):
        """
        Bridge a Zenoh key to ROS 2.
        
        Creates a Zenoh subscription that forwards messages to ROS 2.
        
        Args:
            zenoh_key: Zenoh key expression (e.g., "/robot/robot-01/mission/command")
            ros2_topic: ROS 2 topic name (e.g., "/platform/mission/command")
            msg_type: ROS 2 message type class
            qos_profile: ROS 2 QoS profile (defaults to default QoS)
        """
        if self.ros2_node is None:
            raise RuntimeError("ROS 2 node required for Zenoh→ROS2 bridging")
        
        # Create ROS 2 publisher
        if qos_profile is None:
            from rclpy.qos import QoSProfile
            qos_profile = QoSProfile(depth=10)
        
        publisher = self.ros2_node.create_publisher(
            msg_type,
            ros2_topic,
            qos_profile
        )
        
        def callback(sample: zenoh.Sample):
            # Deserialize from Zenoh
            data = sample.payload.to_bytes()
            msg = deserialize_ros2_message(data, msg_type)
            # Publish to ROS 2
            publisher.publish(msg)
        
        # Create Zenoh subscription
        zenoh_sub = self.zenoh_bridge.subscribe(zenoh_key, callback)
        
        self._zenoh_to_ros2_bridges[zenoh_key] = (zenoh_sub, publisher)
        print(f"[Bridge] Zenoh→ROS2: {zenoh_key} → {ros2_topic}")
    
    def bridge_bidirectional(
        self,
        ros2_topic: str,
        zenoh_key: str,
        msg_type: type,
        qos_profile: Optional[Any] = None
    ):
        """
        Bridge a topic bidirectionally between ROS 2 and Zenoh.
        
        Args:
            ros2_topic: ROS 2 topic name
            zenoh_key: Zenoh key expression
            msg_type: ROS 2 message type class
            qos_profile: ROS 2 QoS profile
        """
        self.bridge_ros2_to_zenoh(ros2_topic, zenoh_key, msg_type, qos_profile)
        self.bridge_zenoh_to_ros2(zenoh_key, ros2_topic, msg_type, qos_profile)
    
    def unbridgeall(self):
        """Remove all active bridges."""
        # Unsubscribe ROS 2 subscriptions
        for topic, (subscription, _) in self._ros2_to_zenoh_bridges.items():
            self.ros2_node.destroy_subscription(subscription)
        self._ros2_to_zenoh_bridges.clear()
        
        # Unsubscribe Zenoh subscriptions and destroy ROS 2 publishers
        for key, (zenoh_sub, publisher) in self._zenoh_to_ros2_bridges.items():
            zenoh_sub.undeclare()
            self.ros2_node.destroy_publisher(publisher)
        self._zenoh_to_ros2_bridges.clear()


def load_bridge_config(config_path: str, robot_id: str) -> dict:
    """
    Load bridge configuration from YAML file.
    
    Args:
        config_path: Path to bridge_config.yaml
        robot_id: Robot ID for template substitution
    
    Returns:
        Dictionary with bridge configuration
    """
    import yaml
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Substitute ${robot_id} in all string values
    def substitute(obj):
        if isinstance(obj, str):
            return obj.replace('${robot_id}', robot_id)
        elif isinstance(obj, dict):
            return {k: substitute(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [substitute(item) for item in obj]
        else:
            return obj
    
    return substitute(config)
