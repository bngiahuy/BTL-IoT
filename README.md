# EchoHome – an offline voice-controlled smart home

Smart Home IoT assignment (YoloUNO ESP32-S3 + CoreIOT), Ho Chi Minh City University of Technology (HCMUT).

| Member | Student ID | Role |
|---|---|---|
| Lê Ngọc Minh Thư | 2570331 | System integration: PC gateway, CoreIOT (dashboard, rule chain, notifications), report |
| Bùi Nguyễn Gia Huy | 2570201 | Voice recognition (TinyML, Edge Impulse model, voice tests) |
| Phạm Minh Quang | 2570302 | Hardware and device firmware (hub, node, web, OTA) |

Secrets (`secrets.h`, `.env`) are **not** in this repository. Copy the `*.example` files and fill in your own values (see [HANDOFF.md](HANDOFF.md)).

> **Quick start (Windows):** run `START_HERE.bat` or follow [HANDOFF.md](HANDOFF.md) for a step-by-step PowerShell guide (including the `SmartHome-Hub-Setup` Wi-Fi portal).


Two YoloUNO boards, a PC gateway and CoreIOT. A **node** reads a DHT20 and sends it by ESP-NOW to the **hub**. The hub drives a fan and a light, serves a local web page and REST API, talks to CoreIOT over MQTT (telemetry, RPC, OTA) and recognises voice commands. A PC **gateway** polls the hub and bridges it to CoreIOT as a child device. Full design: `iot_smarthome_implementation_guide.md` (the guide). Report draft: `docs/report_draft.md`.

```
                       ┌────────────────────────────────┐
                       │ CoreIOT (cloud)                │
                       │ Dashboard · RuleChain ·        │
                       │ Notification · OTA repository  │
                       └───▲──────────────────────▲─────┘
      MQTT (direct model)  │                      │  MQTT Gateway API
 ┌─────────────────────────┘                      │
 │                                    ┌───────────┴───────────┐
 │                                    │ PC IoT Gateway        │
 │                                    │ Python + local UI     │
 │                                    └───────────▲───────────┘
 │                                                │ HTTP (hub REST API)
┌┴────────────────────────────────────────────────┴─┐   ESP-NOW   ┌────────────────────┐
│ YoloUNO #1 "HUB"                                  │◄────────────│ YoloUNO #2 "NODE"  │
│ I2S mic · fan · light · web server · OTA · KWS    │             │ DHT20 (I2C)        │
└───────────────────────────────────────────────────┘             └────────────────────┘
```

## Repository layout

| Path | Content |
|---|---|
| `firmware/common/` | `protocol.h` (ESP-NOW packet), `audio_frontend.h` (shared PCM conversion) |
| `firmware/hub/` | PlatformIO project: `env:hub` (firmware), `env:capture` (mic capture for dataset); `include/pins.h`, `include/secrets.h.example`, `data/index.html` (LittleFS web page) |
| `firmware/node/` | PlatformIO project `env:node` (DHT20 -> ESP-NOW) |
| `gateway/` | `gateway.py` (Flask UI on :5000 + MQTT Gateway API), `.env.example`, `test_gateway.py` |
| `tools/audio/` | dataset collection, augmentation, Edge Impulse upload/train scripts, see its README |
| `tools/*.py` | voice tests (`voice_test.py`, `loop_test.py`, `phone_mic_test.py`, `phone_file_test.py`), measurements |
| `HANDOFF.md` | step-by-step guide to run everything on another machine |
| `tools/mqtt/` | `fake_hub.py` (credential/RPC test), see its README |
| `coreiot/` | CoreIOT setup steps (`coreiot/README.md`); put exported dashboard / rule-chain JSON here |
| `docs/` | `hub-api.md`, `report_draft.md`, `evidence/` |

## Prerequisites

- PlatformIO Core (`pip install platformio`) or the VS Code extension; Python 3.10+; USB-C **data** cables.
- Two YoloUNO (ESP32-S3) boards, DHT20, INMP441 mic, fan and light (wiring in guide 4.3). Tested pins (`firmware/hub/include/pins.h`):
  fan GPIO10 (port D8-D7); light GPIO18 (port D10-D9, addressable, `LIGHT_BRIGHTNESS 100`); mic SCK 7 / WS 8 / SD 9 on header pins 4/5/6; DHT20 on the node's I2C1; status LED 45.
- Each folder has its own virtual environment (all git-ignored): `firmware/.venv` (PlatformIO), `gateway/.venv`, `tools/.venv`. Create one with `python -m venv .venv` and `.venv\Scripts\python.exe -m pip install -r requirements.txt` (or use `uv` if installed).
- CoreIOT account. Hub and PC on the same **2.4 GHz** Wi-Fi network (ESP32 does not support 5 GHz). Check the board's COM port in Windows Device Manager (`VID:PID 303A:1001`, e.g. `COM3` or `COM5`).

## Step by step

1. **CoreIOT devices and tokens**: follow `coreiot/README.md` (devices `smarthome-hub`, `smarthome-gateway`, copy both access tokens and the MQTT host/port).
2. **Hub secrets**: copy `firmware/hub/include/secrets.h.example` to `firmware/hub/include/secrets.h` (`Copy-Item` in PowerShell or `cp` in bash) and fill `WIFI_SSID` (**2.4 GHz only**), `WIFI_PASSWORD`, `COREIOT_HOST`, `COREIOT_PORT`, `DEVICE_TOKEN`. The file is git-ignored. Check pins/polarity in `firmware/hub/include/pins.h` against your bring-up tests. *(If the hub cannot join Wi-Fi within ~45 s, it opens a setup AP `SmartHome-Hub-Setup` / `smarthome1` at `http://192.168.4.1` so you can change Wi-Fi without reflashing.)*
3. **Flash the hub** over USB (PlatformIO from `firmware/.venv`, replace `COM5` with your hub's COM port):
   ```
   cd firmware/hub
   ..\.venv\Scripts\pio.exe run -e hub -t upload --upload-port COM5
   ..\.venv\Scripts\pio.exe run -e hub -t uploadfs --upload-port COM5   # web page (data/index.html)
   ```
   **After every USB flash, unplug and replug the board** (a software reset leaves it in download mode). If the upload fails with "No serial data received", hold BOOT while plugging it in.
4. **Hub MAC**: the hub does not print its MAC at boot. Read it from `http://<hub-ip>/api/info` (`mac`) or the `mac` client attribute of `smarthome-hub` on CoreIOT. The hub IP is in the serial line `[WEB] http://smarthome-hub.local (<ip>)`.
5. **Node**: edit `HUB_MAC` in `firmware/node/src/main.cpp` (currently the placeholder `AA:BB:CC:DD:EE:FF`), then
   ```
   cd firmware/node
   ..\.venv\Scripts\pio.exe run -e node -t upload --upload-port COM6
   ```
   The node scans Wi-Fi channels itself to find the hub (`[NOW] hub found on channel N`).
6. **Gateway**:
   ```powershell
   cd gateway
   python -m venv .venv
   .venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
   python -m pip install -r requirements.txt
   copy .env.example .env          # fill COREIOT_HOST, GATEWAY_TOKEN, HUB_URL (use the hub IP if .local fails)
   python gateway.py
   ```
   `gateway.py` reads `gateway/.env` itself. Local UI: <http://localhost:5000> (or `https://localhost:5000` when `GATEWAY_HTTPS=1`; accept the self-signed certificate warning in the browser).
7. **Web UIs**: hub page `http://smarthome-hub.local/` (or IP), REST API in `docs/hub-api.md` (`/api/status`, `/api/fan`, `/api/light`, `/api/info`; POST needs `-H "Content-Type: application/json"`); gateway page on :5000; CoreIOT dashboard per `coreiot/README.md`.
8. **Voice**, two paths:
   - **(a) Hub mic + on-device model** (works offline). The Edge Impulse model `smarthome_voice` is integrated (`firmware/hub/lib/smarthome_voice`, `HAS_VOICE_MODEL` in `platformio.ini`); decision rule and thresholds are in `HANDOFF.md` section 5. The serial mock (`bat_den` + Enter) still works.
   - **(b) Phone / laptop voice via the gateway page**: with `VOICE_ON_HUB=1` the clip is classified by the hub's TinyML model; with `VOICE_ON_HUB=0` the gateway decodes it (`imageio-ffmpeg`) and recognises Vietnamese with Google's speech service (`SpeechRecognition`, needs internet on the PC), then maps bật/mở/tắt + đèn/quạt to a command. Run the gateway with `GATEWAY_HTTPS=1` (and set the PC's Windows Wi-Fi profile to **Private** so the phone can reach port 5000), open `https://<PC-IP>:5000` on the phone (same Wi-Fi), accept the self-signed certificate, and tap the mic button.
9. **Voice dataset** (T05) can come from the hub mic (`collect.py`) or from phone recordings (`import_phone.py`, see `tools/audio/README.md`):
   ```powershell
   cd firmware/hub && ..\.venv\Scripts\pio.exe run -e capture -t upload --upload-port COM5   # replug, close serial monitors
   cd ..\..\tools && python -m venv .venv && .venv\Scripts\python.exe -m pip install -r requirements.txt
   cd audio
   python collect.py --port COM5 --monitor
   python collect.py --port COM5 --speaker an --session s1 --auto 40 --count 200 --labels bat_den
   ```
   WAVs go to `tools/audio/dataset/<label>/` (git-ignored). Flash `env:hub` again afterwards.
10. **OTA**: set `FW_VERSION` in `firmware/hub/include/pins.h` (keep `FW_TITLE "smarthome-hub"`) and build `pio run -e hub`. Ready binaries are in `firmware/hub/ota/` (`firmware-1.0.0.bin`, `firmware-1.1.0.bin`). Upload one as an OTA package in CoreIOT (title `smarthome-hub`, version string = `FW_VERSION`, device profile `smarthome-hub-profile`) and assign it (`coreiot/README.md`). Status LED: green = 1.0.0, blue = 1.1.0.
11. **Tests**: `cd gateway && .venv\Scripts\python.exe -m pip install pytest && .venv\Scripts\python.exe -m pytest` *(note: `test_voice_audio_route` expects `VOICE_ON_HUB=0`/unset; with `VOICE_ON_HUB=1` 24/25 pass)*; `cd tools && .venv\Scripts\python.exe -m pip install pytest && .venv\Scripts\python.exe -m pytest audio mqtt`. MQTT credential check: `HUB_TOKEN=... COREIOT_HOST=... python tools/mqtt/fake_hub.py --once`.

## Factors -> code

| Code | Feature | Where |
|---|---|---|
| T06 | ESP-NOW node -> hub | `firmware/node/src/main.cpp`, `firmware/hub/src/sensors_rx.cpp`, `firmware/common/protocol.h` |
| T07 | Hub web server + REST | `firmware/hub/src/web.cpp`, `firmware/hub/data/index.html`, `docs/hub-api.md` |
| T11 | Dashboard, telemetry, RPC | `firmware/hub/src/cloud.cpp`, `firmware/hub/src/state.cpp`, `coreiot/README.md` |
| T12 / T13 | Rule chain auto fan, notification | Cloud-side: `coreiot/README.md` (device only answers `setFan`, `cloud.cpp`) |
| T14 | OTA over MQTT | `firmware/hub/src/ota.cpp`, `cloud.cpp` (`v2/fw/response`), `pins.h` (`FW_VERSION`) |
| T04 / N02 | Voice -> actuator on the hub | `firmware/hub/src/kws.cpp` (`smarthome_voice` TinyML model; serial mock also supported), `actuators.cpp`, `firmware/common/audio_frontend.h` |
| T05 | Data collection tool | `firmware/hub/src/capture.cpp`, `tools/audio/` (training/export: not in repo) |
| T08 / T10 | PC gateway and local UI | `gateway/gateway.py` |

## Known limitations

- On-device voice accuracy is measured on small samples (see `HANDOFF.md` section 5.2); the training scripts are in `tools/audio/`. Phone voice needs https and a network profile that lets the phone reach the PC.
- ESP-NOW follows the router's Wi-Fi channel; after a router channel change the node rescans (measure in M-03).
- `smarthome-hub.local` may not resolve on Windows without Bonjour; use the IP.
- Hub REST API has no authentication: local network only.
