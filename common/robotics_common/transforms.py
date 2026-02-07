"""
Coordinate transformation utilities.
"""

from typing import Tuple
import numpy as np
from transforms3d import euler, quaternions


class Transform3D:
    """Represents a 3D transformation (position + orientation)."""
    
    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        z: float = 0.0,
        qx: float = 0.0,
        qy: float = 0.0,
        qz: float = 0.0,
        qw: float = 1.0,
    ):
        """
        Initialize a 3D transform.
        
        Args:
            x, y, z: Position in meters
            qx, qy, qz, qw: Orientation quaternion (qw is scalar part)
        """
        self.position = np.array([x, y, z])
        self.quaternion = np.array([qw, qx, qy, qz])  # Scalar-first format
    
    def to_matrix(self) -> np.ndarray:
        """Convert to 4x4 homogeneous transformation matrix."""
        mat = np.eye(4)
        mat[:3, :3] = quaternions.quat2mat(self.quaternion)
        mat[:3, 3] = self.position
        return mat
    
    @classmethod
    def from_matrix(cls, matrix: np.ndarray) -> "Transform3D":
        """Create from 4x4 homogeneous transformation matrix."""
        quat = quaternions.mat2quat(matrix[:3, :3])
        pos = matrix[:3, 3]
        return cls(
            x=pos[0], y=pos[1], z=pos[2],
            qx=quat[1], qy=quat[2], qz=quat[3], qw=quat[0]
        )
    
    def inverse(self) -> "Transform3D":
        """Return the inverse transform."""
        mat_inv = np.linalg.inv(self.to_matrix())
        return Transform3D.from_matrix(mat_inv)
    
    def __mul__(self, other: "Transform3D") -> "Transform3D":
        """Compose two transforms."""
        mat = self.to_matrix() @ other.to_matrix()
        return Transform3D.from_matrix(mat)


def quaternion_to_euler(qx: float, qy: float, qz: float, qw: float) -> Tuple[float, float, float]:
    """
    Convert quaternion to Euler angles (roll, pitch, yaw) in radians.
    
    Args:
        qx, qy, qz, qw: Quaternion components (qw is scalar)
    
    Returns:
        Tuple of (roll, pitch, yaw) in radians
    """
    quat = np.array([qw, qx, qy, qz])  # Scalar-first
    roll, pitch, yaw = euler.quat2euler(quat, 'sxyz')
    return roll, pitch, yaw


def euler_to_quaternion(roll: float, pitch: float, yaw: float) -> Tuple[float, float, float, float]:
    """
    Convert Euler angles to quaternion.
    
    Args:
        roll, pitch, yaw: Euler angles in radians
    
    Returns:
        Tuple of (qx, qy, qz, qw)
    """
    quat = euler.euler2quat(roll, pitch, yaw, 'sxyz')
    return quat[1], quat[2], quat[3], quat[0]  # Return as (qx, qy, qz, qw)
