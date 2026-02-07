"""
Robotics SDK - Base classes for building robot implementations.

This SDK provides base classes that target repos inherit from to implement
robot-specific perception, control, and hardware interfaces.
"""

__version__ = "0.1.0"

from .robot_base import RobotBase
from .perception_base import PerceptionBase
from .control_base import ControlBase

__all__ = [
    "RobotBase",
    "PerceptionBase",
    "ControlBase",
]
