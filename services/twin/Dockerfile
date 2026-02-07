# Multi-arch Dockerfile for Digital Twin Service
# Supports: linux/amd64, linux/arm64

FROM ros:humble

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3-pip \
    build-essential \
    cmake \
    libboost-all-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy common packages
COPY ../../common /app/common
RUN pip3 install -e /app/common/robotics_common
RUN pip3 install -e /app/common/robotics_sdk

# Copy service source
COPY src/ /app/src/
COPY config/ /app/config/

# Set Python path
ENV PYTHONPATH=/app:$PYTHONPATH

# Create data directories
RUN mkdir -p /data/twin

# Run twin service
CMD ["python3", "src/main.py"]
