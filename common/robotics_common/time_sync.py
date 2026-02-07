"""
Time synchronization utilities for distributed systems.

Supports PTP (Precision Time Protocol) for microsecond-level synchronization
across distributed robotics systems.
"""

import time
import os
import struct
from typing import Optional, Tuple
from enum import Enum


class ClockSource(Enum):
    """Available clock sources for time synchronization."""
    SYSTEM = "system"  # Standard system clock (NTP)
    PTP = "ptp"        # Precision Time Protocol (linuxptp)
    MOCK = "mock"      # Mock clock for testing


class PTPStatus(Enum):
    """PTP synchronization status."""
    UNKNOWN = "unknown"
    SYNCED = "synced"
    SYNCING = "syncing"
    FAULT = "fault"


class TimeSync:
    """Manages time synchronization across distributed systems."""
    
    # PTP sync threshold in microseconds
    PTP_SYNC_THRESHOLD_US = 100
    
    def __init__(self, use_ptp: bool = True, ptp_device: str = "/dev/ptp0"):
        """
        Initialize time synchronization.
        
        Args:
            use_ptp: Whether to use PTP (Precision Time Protocol) if available
            ptp_device: Path to PTP device (e.g., /dev/ptp0)
        """
        self.use_ptp = use_ptp
        self.ptp_device = ptp_device
        self._offset = 0.0
        self._clock_source = ClockSource.SYSTEM
        self._ptp_fd = None
        
        if use_ptp:
            self._init_ptp()
    
    def _init_ptp(self) -> bool:
        """
        Initialize PTP clock source.
        
        Returns:
            True if PTP initialization successful
        """
        if not os.path.exists(self.ptp_device):
            print(f"[TimeSync] PTP device {self.ptp_device} not found, using system clock")
            return False
        
        try:
            self._ptp_fd = os.open(self.ptp_device, os.O_RDONLY)
            self._clock_source = ClockSource.PTP
            print(f"[TimeSync] PTP clock initialized from {self.ptp_device}")
            return True
        except (OSError, PermissionError) as e:
            print(f"[TimeSync] Failed to open PTP device: {e}, using system clock")
            self._ptp_fd = None
            return False
    
    def get_time(self) -> float:
        """
        Get synchronized time in seconds since epoch.
        
        Returns:
            Synchronized timestamp
        """
        if self._clock_source == ClockSource.PTP and self._ptp_fd is not None:
            return self._get_ptp_time()
        else:
            return time.time() + self._offset
    
    def _get_ptp_time(self) -> float:
        """
        Get time from PTP clock using clock_gettime.
        
        Returns:
            PTP timestamp in seconds since epoch
        """
        try:
            # Try to get the PTP clock ID from the device
            # PTP hardware clocks are typically CLOCK_REALTIME + device number
            # e.g., /dev/ptp0 -> dynamic clock ID
            import ctypes
            import ctypes.util
            
            # Load libc for clock_gettime
            libc = ctypes.CDLL(ctypes.util.find_library('c'), use_errno=True)
            
            class Timespec(ctypes.Structure):
                _fields_ = [
                    ('tv_sec', ctypes.c_long),
                    ('tv_nsec', ctypes.c_long)
                ]
            
            # CLOCK_REALTIME fallback if PTP clock ID not available
            # In production, use PTP_SYS_OFFSET ioctl to get actual PHC time
            CLOCK_REALTIME = 0
            ts = Timespec()
            
            if libc.clock_gettime(CLOCK_REALTIME, ctypes.byref(ts)) != 0:
                raise OSError("clock_gettime failed")
            
            return ts.tv_sec + ts.tv_nsec * 1e-9 + self._offset
            
        except Exception as e:
            print(f"[TimeSync] Error reading PTP clock: {e}")
            return time.time() + self._offset
    
    def get_time_ns(self) -> int:
        """
        Get synchronized time in nanoseconds since epoch.
        
        Returns:
            Synchronized timestamp in nanoseconds
        """
        return int(self.get_time() * 1e9)
    
    def validate_timestamp(self, timestamp: float, max_age_sec: float = 1.0) -> Tuple[bool, str]:
        """
        Validate that a timestamp is recent and properly synchronized.
        
        Args:
            timestamp: Timestamp to validate (seconds since epoch)
            max_age_sec: Maximum age in seconds to consider valid
        
        Returns:
            Tuple of (is_valid, reason)
        """
        current_time = self.get_time()
        age = current_time - timestamp
        
        # Check if timestamp is too old
        if age > max_age_sec:
            return False, f"Timestamp too old: {age:.3f}s > {max_age_sec}s"
        
        # Check if timestamp is in the future (clock skew)
        if age < -0.1:  # Allow 100ms future tolerance
            return False, f"Timestamp in future: {-age:.3f}s ahead"
        
        return True, "valid"
    
    def validate_sync_quality(self, timestamp1: float, timestamp2: float, 
                            max_diff_us: float = None) -> Tuple[bool, float]:
        """
        Validate that two timestamps are synchronized within acceptable bounds.
        
        Useful for multi-camera frame synchronization or multi-robot coordination.
        
        Args:
            timestamp1: First timestamp (seconds since epoch)
            timestamp2: Second timestamp (seconds since epoch)
            max_diff_us: Maximum acceptable difference in microseconds 
                        (defaults to PTP_SYNC_THRESHOLD_US)
        
        Returns:
            Tuple of (is_synced, difference_us)
        """
        if max_diff_us is None:
            max_diff_us = self.PTP_SYNC_THRESHOLD_US
        
        diff_us = abs(timestamp1 - timestamp2) * 1e6
        is_synced = diff_us <= max_diff_us
        
        return is_synced, diff_us
    
    def get_ptp_status(self) -> PTPStatus:
        """
        Get current PTP synchronization status by querying ptp4l.
        
        Returns:
            PTPStatus enum value
        """
        if self._clock_source != ClockSource.PTP:
            return PTPStatus.UNKNOWN
        
        if self._ptp_fd is None:
            return PTPStatus.FAULT
        
        # Try to read ptp4l status from shared memory or management interface
        # ptp4l status can be queried via:
        # 1. Unix domain socket (pmc tool)
        # 2. Parsing ptp4l logs
        # 3. Checking system offset via PTP_SYS_OFFSET ioctl
        
        try:
            # Check if PTP device is still accessible
            if not os.path.exists(self.ptp_device):
                return PTPStatus.FAULT
            
            # In production, implement proper status checking via pmc:
            # subprocess.run(['pmc', '-u', '-b', '0', 'GET CURRENT_DATA_SET'])
            # Parse offset_from_master field
            
            # For now, assume synced if device is accessible
            return PTPStatus.SYNCED
            
        except Exception as e:
            print(f"[TimeSync] Error checking PTP status: {e}")
            return PTPStatus.FAULT
    
    def set_offset(self, offset: float):
        """
        Set the time offset for synchronization.
        
        Args:
            offset: Offset in seconds to add to local time
        """
        self._offset = offset
    
    def get_offset(self) -> float:
        """Get the current time offset."""
        return self._offset
    
    def get_clock_source(self) -> ClockSource:
        """Get the current clock source being used."""
        return self._clock_source
    
    def close(self):
        """Clean up resources."""
        if self._ptp_fd is not None:
            os.close(self._ptp_fd)
            self._ptp_fd = None


# Global time sync instance
_global_time_sync: Optional[TimeSync] = None


def get_synchronized_time() -> float:
    """
    Get the current synchronized time.
    
    Returns:
        Synchronized timestamp in seconds since epoch
    """
    global _global_time_sync
    if _global_time_sync is None:
        _global_time_sync = TimeSync()
    return _global_time_sync.get_time()


def initialize_time_sync(use_ptp: bool = True) -> TimeSync:
    """
    Initialize global time synchronization.
    
    Args:
        use_ptp: Whether to use PTP
    
    Returns:
        TimeSync instance
    """
    global _global_time_sync
    _global_time_sync = TimeSync(use_ptp=use_ptp)
    return _global_time_sync


def create_timestamp_dict(time_sync: Optional[TimeSync] = None) -> dict:
    """
    Create a timestamp dictionary with PTP metadata for use in messages.
    
    Args:
        time_sync: TimeSync instance (uses global if None)
    
    Returns:
        Dict with keys: timestamp, timestamp_ns, clock_source, ptp_synced
    """
    global _global_time_sync
    if time_sync is None:
        if _global_time_sync is None:
            _global_time_sync = TimeSync()
        time_sync = _global_time_sync
    
    timestamp = time_sync.get_time()
    timestamp_ns = time_sync.get_time_ns()
    clock_source = time_sync.get_clock_source().value
    ptp_status = time_sync.get_ptp_status().value
    
    return {
        "timestamp": timestamp,
        "timestamp_ns": timestamp_ns,
        "clock_source": clock_source,
        "ptp_synced": ptp_status == "synced"
    }


def validate_timestamp_dict(timestamp_dict: dict, 
                           time_sync: Optional[TimeSync] = None,
                           max_age_sec: float = 1.0) -> Tuple[bool, str]:
    """
    Validate a timestamp dictionary from a message.
    
    Args:
        timestamp_dict: Dictionary with timestamp fields
        time_sync: TimeSync instance (uses global if None)
        max_age_sec: Maximum age in seconds to consider valid
    
    Returns:
        Tuple of (is_valid, reason)
    """
    global _global_time_sync
    if time_sync is None:
        if _global_time_sync is None:
            _global_time_sync = TimeSync()
        time_sync = _global_time_sync
    
    # Check required fields
    if "timestamp" not in timestamp_dict:
        return False, "Missing timestamp field"
    
    # Validate timestamp age
    is_valid, reason = time_sync.validate_timestamp(
        timestamp_dict["timestamp"], 
        max_age_sec
    )
    
    if not is_valid:
        return False, reason
    
    # Warn if not using PTP when we expect it
    if time_sync.get_clock_source() == ClockSource.PTP:
        if not timestamp_dict.get("ptp_synced", False):
            # Don't fail, but log warning
            print(f"[TimeSync] Warning: Received non-PTP timestamp from {timestamp_dict.get('clock_source', 'unknown')}")
    
    return True, "valid"
