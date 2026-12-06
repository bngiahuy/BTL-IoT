# MQTT test tools (guide 6.3)

Credentials come from the environment (never commit tokens).

    pip install -r ../requirements.txt
    HUB_TOKEN=... COREIOT_HOST=... python fake_hub.py          # telemetry every 10 s + answers RPC
    HUB_TOKEN=... COREIOT_HOST=... python fake_hub.py --once   # one reading

Same with mosquitto:

    mosquitto_pub -d -q 1 -h <HOST> -p 1883 -t "v1/devices/me/telemetry" -u "<HUB_TOKEN>" -m '{"temperature":25.5,"humidity":60}'
    mosquitto_sub -d -q 1 -h <HOST> -p 1883 -t "v1/devices/me/rpc/request/+" -u "<HUB_TOKEN>"

Gateway child device: use the gateway token and topics `v1/gateway/telemetry`, `v1/gateway/rpc` (guide Appendix A).
