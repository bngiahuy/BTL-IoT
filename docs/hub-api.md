# Hub REST API

Served by the hub on port 80 (`http://smarthome-hub.local` or its IP). No authentication: use on the local network only. Works without Internet.

| Endpoint | Method | Body | Reply |
|---|---|---|---|
| `/` | GET | | Web page (`data/index.html`, LittleFS) |
| `/api/status` | GET | | Telemetry keys of guide 6.4 + `fw_version` |
| `/api/fan` | POST | `{"on":true}` | `{"fan":true}` |
| `/api/light` | POST | `{"on":true}` | `{"light":true}` |
| `/api/info` | GET | | `mac`, `ip`, `channel`, `free_heap`, `flash_size` |

`temperature` and `humidity` are omitted until the first node packet arrives. A body that is not JSON with a boolean `on` gets HTTP 400.

```bash
curl http://smarthome-hub.local/api/status
# {"temperature":25.3,"humidity":61.2,"node_online":true,"pkt_loss_pct":1.2,"light":false,"fan":true,
#  "last_cmd":"bat_quat","last_cmd_conf":0.91,"last_cmd_src":"voice","wifi_rssi":-55,"uptime_s":1234,"fw_version":"1.0.0"}

curl -X POST http://smarthome-hub.local/api/fan   -H "Content-Type: application/json" -d '{"on":true}'    # {"fan":true}
curl -X POST http://smarthome-hub.local/api/light -H "Content-Type: application/json" -d '{"on":false}'   # {"light":false}
curl http://smarthome-hub.local/api/info
```

If `.local` does not resolve (common on Windows without Bonjour), use the IP printed on serial (`[WEB] http://smarthome-hub.local (<ip>)`).
