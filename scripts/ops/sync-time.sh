#!/bin/bash
# Configure PTP (Precision Time Protocol) for distributed time sync

set -e

echo "Configuring PTP time synchronization..."

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Please run as root (sudo)"
    exit 1
fi

# Install PTP daemon if not present
if ! command -v ptp4l &> /dev/null; then
    echo "Installing linuxptp..."
    apt-get update && apt-get install -y linuxptp
fi

# Determine network interface
IFACE=${NETWORK_INTERFACE:-eth0}
echo "Using interface: $IFACE"

# PTP role (master or slave)
ROLE=${PTP_ROLE:-slave}

if [ "$ROLE" = "master" ]; then
    echo "Configuring as PTP master..."
    ptp4l -i $IFACE -m -s &
else
    echo "Configuring as PTP slave..."
    # Specify master clock IP if provided
    if [ -n "$PTP_MASTER" ]; then
        ptp4l -i $IFACE -m -s -M $PTP_MASTER &
    else
        ptp4l -i $IFACE -m -s &
    fi
fi

# Sync system clock to PTP
phc2sys -s $IFACE -m &

echo "PTP sync started (logs: journalctl -u ptp4l)"
echo "Note: Add to systemd for persistent sync"
