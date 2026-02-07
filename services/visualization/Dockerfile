FROM ros:humble
RUN apt-get update && apt-get install -y python3-pip && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt
COPY ../../common /app/common
RUN pip3 install -e /app/common/robotics_common
COPY src/ /app/src/
ENV PYTHONPATH=/app:$PYTHONPATH
EXPOSE 8080
CMD ["python3", "src/main.py"]
