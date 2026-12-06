"""Publish fake hub telemetry (guide 6.3/6.4 keys) and answer RPC as the hub.

  HUB_TOKEN=<token of smarthome-hub> COREIOT_HOST=<host> python fake_hub.py [--once | --temps 35,25]

Without --once it publishes every 10 s and answers setFan/setLight/getFan/getLight sent from CoreIOT.
"""
import argparse
import json
import os
import random
import time

import paho.mqtt.client as mqtt

state = {"light": False, "fan": False}


def telemetry(start, temp=None):
    return {
        "temperature": temp if temp is not None else round(random.uniform(24, 34), 1), "humidity": round(random.uniform(50, 70), 1),
        "node_online": True, "pkt_loss_pct": 0.0, "light": state["light"], "fan": state["fan"],
        "last_cmd": "bat_quat", "last_cmd_conf": 0.9, "last_cmd_src": "dashboard",
        "wifi_rssi": -55, "uptime_s": int(time.time() - start),
    }


def answer(method, params):
    """Return the RPC reply body per guide 6.4 (None = unknown method)."""
    if method in ("setFan", "setLight"):
        key = "fan" if method == "setFan" else "light"
        state[key] = params in (True, "true", 1)
        return {key: state[key]}
    if method in ("getFan", "getLight"):
        return state["fan" if method == "getFan" else "light"]
    return None


def on_message(client, userdata, msg):
    method = json.loads(msg.payload).get("method")
    params = json.loads(msg.payload).get("params")
    reply = answer(method, params)
    print("RPC", msg.topic, method, params, "->", reply)
    if reply is not None:
        client.publish(msg.topic.replace("request", "response"), json.dumps(reply), qos=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="publish one reading and exit")
    ap.add_argument("--temps", help="comma list, e.g. 35,25: publish these temperatures 10 s apart, then exit")
    args = ap.parse_args()
    temps = [float(t) for t in args.temps.split(",")] if args.temps else None
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(os.environ["HUB_TOKEN"])
    client.on_message = on_message
    client.connect(os.environ["COREIOT_HOST"], int(os.getenv("COREIOT_PORT", "1883")))
    client.subscribe("v1/devices/me/rpc/request/+", qos=1)
    client.loop_start()
    start = time.time()
    try:
        while True:
            temp = temps.pop(0) if temps else None
            client.publish("v1/devices/me/telemetry", json.dumps(telemetry(start, temp)), qos=1).wait_for_publish()
            if args.once or temps == []:
                time.sleep(5 if temps == [] else 0)  # let the last rule-chain RPC arrive
                break
            time.sleep(10)
    except KeyboardInterrupt:
        pass
    client.loop_stop()


if __name__ == "__main__":
    main()
