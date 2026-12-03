import json
import os
import random
import signal
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

MQTT_HOST = os.getenv("MQTT_HOST", "10.99.0.100")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_KEEPALIVE = int(os.getenv("MQTT_KEEPALIVE", "60"))
MQTT_QOS = int(os.getenv("MQTT_QOS", "1"))
MQTT_RETAIN = os.getenv("MQTT_RETAIN", "false").lower() == "true"

PUBLISH_INTERVAL = float(os.getenv("PUBLISH_INTERVAL", "5"))
SIMULATE_ANOMALIES = os.getenv("SIMULATE_ANOMALIES", "false").lower() == "true"

SENSORS = [
    s.strip()
    for s in os.getenv("ZIGBEE_SENSORS", "zb_sensor_1,zb_sensor_2").split(",")
    if s.strip()
]

running = True


def handle_stop(signum, frame):
    global running
    running = False
    print(f"\n[Zigbee Sim] Arrêt demandé (signal {signum})...")


signal.signal(signal.SIGINT, handle_stop)
signal.signal(signal.SIGTERM, handle_stop)


def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0:
        print(f"[MQTT] Connecté à {MQTT_HOST}:{MQTT_PORT}")
    else:
        print(f"[MQTT] Échec de connexion (code={reason_code})")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties=None):
    if running:
        print(f"[MQTT] Déconnecté (code={reason_code}), reconnexion automatique...")


def build_client() -> mqtt.Client:
    client_id = os.getenv("MQTT_CLIENT_ID", f"zigbee-sim-{os.getpid()}")
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
    )
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)

    # Last Will and Testament pour signaler l'arrêt inattendu du simulateur
    client.will_set(
        topic="zigbee/status",
        payload=json.dumps({"simulator": client_id, "status": "offline"}),
        qos=1,
        retain=True,
    )
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    return client


def generate_sensor_payload(sensor: str, state: dict) -> dict:
    # Légère marche aléatoire autour de la valeur précédente
    state["temp"] = round(
        max(15.0, min(30.0, state["temp"] + random.uniform(-0.6, 0.6))), 1
    )
    state["humidity"] = round(
        max(30.0, min(80.0, state["humidity"] + random.uniform(-1.5, 1.5))), 1
    )
    state["battery"] = max(10, min(100, state["battery"] + random.choice([-1, 0, 0, 0])))
    linkquality = random.randint(80, 200)

    payload = {
        "device": sensor,
        "protocol": "zigbee",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": state["temp"],
        "humidity": state["humidity"],
        "battery": state["battery"],
        "linkquality": linkquality,
    }

    # Injection ponctuelle d'une valeur hors plage pour tester les règles de validation
    if SIMULATE_ANOMALIES and random.random() < 0.1:
        payload["temperature"] = random.choice([-55.0, 75.0])
        payload["anomaly_injected"] = True

    return payload


def main() -> None:
    if not SENSORS:
        raise ValueError("Aucun capteur défini dans ZIGBEE_SENSORS.")

    states = {
        sensor: {
            "temp": round(random.uniform(19.0, 26.5), 1),
            "humidity": round(random.uniform(40.0, 65.0), 1),
            "battery": random.randint(60, 100),
        }
        for sensor in SENSORS
    }

    client = build_client()
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=MQTT_KEEPALIVE)
    client.loop_start()

    client.publish(
        "zigbee/status",
        json.dumps({"simulator": client._client_id.decode(), "status": "online"}),
        qos=1,
        retain=True,
    )
    print(f"[Zigbee Sim] Publication vers {MQTT_HOST}:{MQTT_PORT} (capteurs: {', '.join(SENSORS)})")

    try:
        while running:
            for sensor in SENSORS:
                if not running:
                    break
                data = generate_sensor_payload(sensor, states[sensor])
                msg = json.dumps(data)

                r1 = client.publish(f"zigbee/{sensor}", msg, qos=MQTT_QOS, retain=MQTT_RETAIN)
                r2 = client.publish("zigbee/all", msg, qos=MQTT_QOS, retain=MQTT_RETAIN)

                if r1.rc == mqtt.MQTT_ERR_SUCCESS and r2.rc == mqtt.MQTT_ERR_SUCCESS:
                    print(f"[OK] zigbee/{sensor} -> {msg}")
                else:
                    print(f"[WARN] Publication incomplète pour {sensor} (rc1={r1.rc}, rc2={r2.rc})")

            # Attente fractionnée pour réagir immédiatement à Ctrl+C / SIGTERM
            slept = 0.0
            while running and slept < PUBLISH_INTERVAL:
                step = min(0.5, PUBLISH_INTERVAL - slept)
                time.sleep(step)
                slept += step
    finally:
        client.publish(
            "zigbee/status",
            json.dumps({"simulator": client._client_id.decode(), "status": "offline"}),
            qos=1,
            retain=True,
        )
        client.loop_stop()
        client.disconnect()
        print("[Zigbee Sim] Arrêté proprement.")


if __name__ == "__main__":
    main()
