# Isaac Sim requires x86_64 and NVIDIA GPU
FROM nvcr.io/nvidia/isaac-sim:latest
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt
COPY ../../common /app/common
RUN pip3 install -e /app/common/robotics_common
COPY src/ /app/src/
ENV PYTHONPATH=/app:$PYTHONPATH
CMD ["python3", "src/main.py"]
