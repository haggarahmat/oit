FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends mosquitto-clients && rm -rf /var/lib/apt/lists/*

COPY sim_zigbee.py .

CMD ["python", "-u", "sim_zigbee.py"]
