import json
import os
import random
import subprocess
import time
 
MQTT_HOST = os.getenv("MQTT_HOST", "10.99.0.100")
MQTT_PORT = os.getenv("MQTT_PORT", "1883")
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
 
SENSORS = ["zb_sensor_1", "zb_sensor_2"]
 
def publish(topic: str, payload: str) -> None:
    cmd = ["mosquitto_pub", "-h", MQTT_HOST, "-p", str(MQTT_PORT), "-t", topic, "-m", payload]
    if MQTT_USER:
        cmd.extend(["-u", MQTT_USER])
    if MQTT_PASS:
        cmd.extend(["-P", MQTT_PASS])
    subprocess.run(cmd, check=False)
 
print(f"[Zigbee Sim] Publication vers {MQTT_HOST}:{MQTT_PORT}...")
 
while True:
    for sensor in SENSORS:
        data = {
            "device": sensor,
            "protocol": "zigbee",
            "temperature": round(random.uniform(19.0, 26.5), 1),
            "humidity": round(random.uniform(40.0, 65.0), 1),
            "battery": random.randint(60, 100),
            "linkquality": random.randint(80, 200),
        }
        msg = json.dumps(data)
        publish(f"zigbee/{sensor}", msg)
        publish("zigbee/all", msg)
        print(f"[OK] zigbee/{sensor} -> {msg}")
    time.sleep(5)
