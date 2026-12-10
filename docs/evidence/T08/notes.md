# T08 evidence: PC gateway bridging the hub to CoreIOT (child device)

| File | What it shows |
|---|---|
| `2026-12-11_pytest_gateway.txt` | 25 unit tests of `gateway/gateway.py` passing |
| `2026-12-11_child_device_telemetry.png` | CoreIOT > `smarthome-room-1` > Latest telemetry, last update `2026-12-11 21:54:16`: `temperature_avg 25.22`, `temperature_max 25.23`, `humidity_avg 53.77`, `humidity_max 53.96`, `samples 12` (12 hub readings of 5 s in one 60 s batch), `fan false`, `light false`. The device list on the left shows `smarthome-gateway` and `smarthome-room-1` |

Gateway run on 2026-12-11: `CoreIOT connected: Success` in the gateway log, child device `smarthome-room-1` (created 2026-11-27), telemetry every 60 s through `v1/gateway/telemetry`.

Problem found and fixed on 2026-12-11: the PC has two networks (Ethernet 6 `10.193.x.x` and Wi-Fi `192.168.0.x`). The default route used the Ethernet one, which resets MQTT connections to `app.coreiot.io:1883` right after CONNECT (WinError 10054, tested with a dummy token too, so not a token problem). Binding the MQTT socket to the Wi-Fi address works. Fix: optional `MQTT_BIND_ADDRESS` in `gateway/.env` (code in `gateway.py`, `main()`). Worth one sentence in the report (lessons learned).

TODO(evidence):
- Optional: tab Relations of `smarthome-room-1` (parent gateway).
- Optional: clip of a command from CoreIOT to the child device (RPC `setFan` / `setLight` through the gateway).
