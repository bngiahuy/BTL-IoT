# T07 evidence: local web page and REST API of the hub

| File | What it shows |
|---|---|
| `2026-12-11_web_hub_desktop.png` | Hub web page (`http://192.168.0.46`) on the laptop: temperature 26.6 degC, humidity 55 %, node online, fan and light switches, Wi-Fi -53 dBm, uptime 42 min, firmware 1.2.0 |
| `2026-12-11_web_hub_phone.png` | The same page on a phone connected to the same Wi-Fi (address bar `192.168.0.46`, time 21:18): temperature 26.3 degC, humidity 55 % |
| `2026-12-11_api_status.txt` | `/api/status` and `/api/info` JSON snapshot of the hub (packet loss 0 %) |

Page source: `firmware/hub/data/index.html`, stored in LittleFS and uploaded with `pio run -e hub -t uploadfs` on 2026-12-11 (firmware stays 1.2.0).

Clip (recorded 2026-12-11): https://drive.google.com/file/d/1iEIpslRHZOHqMB7EV_pwpdlDEi2At8S6/view?usp=drivesdk
Planned content: control of fan/light from the phone page, and the red offline banner when the hub loses power. The assistant has not seen the clip: confirm what it really shows, and that Drive sharing is "Anyone with the link".

TODO(evidence):
- A browser or `curl` screenshot of `/api/status` if the report needs the raw JSON next to the page.
