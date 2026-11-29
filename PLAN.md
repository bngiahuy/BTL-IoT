# Project status and remaining work

Updated 2026-11-27. Design: `iot_smarthome_implementation_guide.md` (the guide). Assignment: `ThongBao_BaiTapLon_IoT.docx`. Voice training steps for the team: `instruction.md`.
Deadline: report + code + video on LMS in **week 16** (check the exact date on LMS).

Score formula: `min(8, ΣT) + report (≤2) + min(1, ΣN)`.

## 1. Where we are

| Code | Pts | Feature | Status | Evidence still to capture |
|---|---|---|---|---|
| T06 | 1.5 | ESP-NOW node → hub | ✅ 0 % loss | serial log / API output, photo |
| T07 | 1.0 | Hub web page + REST API | ✅ `http://192.168.0.48/` | phone screenshot, clip toggling fan/light |
| T11 | 1.0 | CoreIOT dashboard "Smart Home" | ✅ live data, switches work | screenshots (normal + alarm), clip |
| T12 | 1.0 | Rule chain `SmartHome-Rules` (auto fan) | ✅ fan on at 29.1 °C, off at 27.7 °C | rule chain screenshot, hand-warming clip, alarm list |
| T13 | 0.5 | `HighTemperature` notification | ✅ web (email not checked) | notification screenshot with time |
| T14 | 2.0 | OTA from CoreIOT | ✅ 1.0.0 → 1.1.0 in 83 s, LED green → blue | OTA package screenshot, `fw_state` history, LED clip |
| T08 | 1.0 | PC gateway | ✅ child `smarthome-room-1` aggregates; CoreIOT RPC → gateway → hub | gateway log, child telemetry screenshot |
| T10 | 1.0 | Gateway local UI | ✅ `https://192.168.0.41:5000`: status, buttons, chart, 🎤 phone voice, voice test log | UI screenshot, clip |
| **Sum** | **9.0 → counted 8** | | | |
| T04 | 1.0 | On-device voice inference | ⏳ waits for the team's model (J3) | |
| T05 | 1.0 | Data collection + training + export | ⏳ capture kit + `mic_echo.py` ready; no dataset yet (test clips deleted 2026-11-27) | |
| N02 | +1 | Voice control (bonus) | 🟡 works today through a **stand-in** (Google STT, needs internet, not TinyML): hub mic always listening + phone 🎤; all 4 commands tested 2026-11-27. Becomes TinyML after J4 | voice clip (after J4) |

The 8-point cap is reached without voice. T04/T05 are a safety margin; N02 is the +1 bonus.

## 2. Remaining work

| Job | What | Who | Status |
|---|---|---|---|
| J2 | Record the voice dataset | team | ⏳ |
| J3 | Train in Edge Impulse, export `smarthome_voice_v1.zip` | team | ⏳ |
| J4 | Model on the hub, phone → hub, OTA 1.2.0 | Claude | ⏳ after J3 |
| J5 | Remaining measurements | team + Claude | partly done |
| J6 | CoreIOT exports, screenshots, photos | team (Claude can export the JSON) | ⏳ |
| J7 | Git commits by each member, then push | team | `git init` done, nothing committed |
| J8 | Report PDF | team | draft in `docs/report_draft.md` |
| J9 | Demo video 5–10 min | team | ⏳ after J4 |

### J2 – Voice dataset (T05), team — full steps in `instruction.md` §1–4
1. Flash capture firmware: `cd firmware/hub`, `pio run -e capture -t upload --upload-port COM5`, then replug.
2. Check the mic first: `python mic_echo.py --port COM5` from `tools/audio`. It must say `ok`: about 1000 peak in silence, 3000–20000 when speaking.
3. Record ≥3 speakers with `collect.py`, and about 30 % phone clips with `import_phone.py`.
4. Test sessions `t1` (hub mic) and `pt1` (phone), about 20 %, on another day or in another room. Never train on them.
5. Clean up, then write `dataset/README.md`. WAVs stay out of Git; share them on a drive.

### J3 – Train and export (T05), team — `instruction.md` §5
- Edge Impulse:
  - 1000 ms window, 16 kHz, MFCC + Keras classifier with augmentation.
  - Target ≥ 90 % test accuracy; check hub and phone separately.
- Export an **Arduino library, int8** as `smarthome_voice_v1.zip`.
- Screenshots of every step + confusion matrix = T05 evidence.
- Check the RAM estimate: about 100 KB or less.

### J4 – Model on the hub (T04, N02), Claude, after J3
The code is **already written** (2026-11-27) and compile-checked against a stub of the Edge Impulse API. Nothing can run until the model exists.
- **Hub:**
  - `kws.cpp`: a capture task fills a 1 s ring buffer; an inference task classifies it every 250 ms. A command must win 2 windows in a row and pass `kwsThreshold`; it then goes through `kwsOnResult`.
  - `web.cpp`: `POST /api/voice_pcm` (multipart, 1 s 16 kHz s16le) runs the same model for the phone.
  - `model_version` attribute = `ei-v<deploy version>`.
  - All of it is behind `-D HAS_VOICE_MODEL`.
- **Gateway:** `VOICE_ON_HUB=1` → the phone audio is decoded, cropped to the loudest 1 s and sent to the hub. The hub mic loop is switched off (the hub listens itself).

Steps when `smarthome_voice_v1.zip` arrives:
1. Unzip into `firmware/hub/lib/smarthome_voice/`. The header must be `smarthome_voice_inferencing.h`, so the Edge Impulse project must be named `smarthome_voice`.
2. Uncomment `-D HAS_VOICE_MODEL` in `firmware/hub/platformio.ini`, then build. Fix any API differences and check RAM (44 % before the model's arena) and that the image fits the OTA slot.
3. Flash over USB and test both mics. Set `VOICE_ON_HUB=1` in `gateway/.env` and restart the gateway.
4. Tune `kwsThreshold` (shared attribute) and the 2-window rule against false triggers.
5. Delete the `MIC_STT` stand-in (`grep -rn MIC_STT`): the `#else` branch in `web.cpp`, and in the gateway `hub_utterance` / `hub_voice_loop` and their test. Google STT can stay as a fallback or go.
6. Bump `FW_VERSION` to 1.2.0 and ship it **by OTA**: extra T14 evidence, and D7 asks for the 1.0.0 / 1.1.0 / 1.2.0 binaries.
7. Measure M-07..M-09 and run the offline test (`instruction.md` §7.2).
- Fallback if the model is not good enough in time: keep the stand-in as the demo, and say clearly in the report that it is cloud STT.

### J5 – Measurements (report section 4)
- **Done:**
  - M-04 telemetry delay 5.7 s (CoreIOT side)
  - M-05 RPC 0.68 s
  - M-10 hub API 38/42 ms
  - M-14 gateway control 88 ms
  - ESP-NOW loss 0 %
  - auto-fan on 15:00:46, off 15:04:18
  - OTA 83 s
  - Data is in `docs/evidence/measurements/`; script `tools/measure_local.py`.
- **Open:**
  - M-01
  - M-02 (ESP-NOW loss by distance)
  - M-03
  - M-06 (rule trigger delay)
  - M-07..M-09 (voice, after J4)
  - M-11 runs 2–3
  - M-12 (2-hour stability run; Claude can log it)
  - M-13

### J6 – Evidence and CoreIOT exports, team
1. Export dashboard and rule chain JSON into `coreiot/`. Claude can do this from the logged-in browser.
2. Screenshots and clips per factor into `docs/evidence/<factor>/` (naming in `docs/evidence/README.md`).
3. Wiring photos of both boards.

### J7 – Git, team (each member commits their own part)
1. Check that `firmware/hub/include/secrets.h` and `gateway/.env` are not staged (both are ignored).
2. Commit in meaningful pieces by owner: firmware, gateway, cloud configs, docs. Commit history is graded.
3. Add the GitHub remote (public, or invite the lecturer), then push.

### J8 – Report PDF, team
1. Start from `docs/report_draft.md` and the lecturer's template.
2. Must contain:
   - ≥ 5 references
   - feature → T/N mapping
   - implementation and results for each part
   - measurements
   - conclusion
   - source-code guide
   - **self-assessment**, **work allocation** and **AI-use** tables
   - what was inherited from sample projects
3. Describe the voice path honestly: TinyML after J4; cloud STT if the stand-in is still used.
4. File name: `[ClassCode]_[GroupCode]_BaoCaoIoT.pdf`.

### J9 – Demo video (5–10 min), team
Script in guide §9.2. Show every factor on real hardware:
- ESP-NOW data
- hub web page
- dashboard control
- auto-fan with hand warming + notification
- OTA with the LED colour change
- gateway UI
- voice from the hub mic and the phone, plus the offline test after J4

## 3. Facts to remember

| Item | Value |
|---|---|
| Hub board | COM5, MAC `10:20:BA:06:58:0C`, IP `192.168.0.48`, 16 MB flash |
| Node board | COM6, MAC `10:20:BA:06:17:00`, DHT20 on I2C1 (GPIO11/12) |
| PC / gateway | `192.168.0.41`; run `GATEWAY_HTTPS=1 python gateway.py` in `gateway/` → `https://192.168.0.41:5000` (accept the certificate) |
| Hub pins (tested) | Fan GPIO10 (port D8-D7); light GPIO18 (port D10-D9, addressable, brightness 100); mic SCK 7 / WS 8 / SD 9 = header holes **4 / 5 / 6**, VDD 3.3, GND + L/R to G; status LED 45 |
| Firmware | hub 1.1.0 (blue LED) + stand-in voice + `src` tagging; OTA binaries in `firmware/hub/ota/` |
| CoreIOT | `app.coreiot.io:1883`; devices `smarthome-hub`, `smarthome-gateway`; profile `smarthome-hub-profile`; rule chain `SmartHome-Rules`; dashboard `Smart Home`; notification rule `SmartHome HighTemperature` |
| Shared attributes | `tempThreshold 30`, `tempHysteresis 2`, `autoFan true`, `kwsThreshold 0.8` |
| Secrets | `firmware/hub/include/secrets.h`, `gateway/.env` (both git-ignored) |
| Audio gain | `AUDIO_GAIN_SHIFT 15` in `firmware/common/audio_frontend.h` |
| Hub `last_cmd_src` | `web` (hub page), `gateway` (gateway buttons and CoreIOT RPC through the gateway), `voice` (hub-mic or phone voice), `dashboard` (CoreIOT RPC to the hub, including the rule chain) |

## 4. Gotchas

- **After every USB flash, unplug and replug the board.** A software reset over USB leaves these boards in download mode. If an upload fails with "No serial data received", hold BOOT while plugging in.
- Serial output needs `ARDUINO_USB_CDC_ON_BOOT=1` (already set). Open the port with DTR/RTS low.
- **The mic jumpers come loose easily.** If voice stops working, flash capture firmware and run `mic_echo.py`:
  - `BROKEN` (stuck at 32768) or `DEAD` (all zeros) means a loose or wrong wire;
  - all zeros can also mean L/R on 3.3 V.
- Hub REST `POST` needs `-H "Content-Type: application/json"`.
- On Windows use `127.0.0.1`, not `localhost` (2 s IPv6 delay). Windows curl mangles Vietnamese text; test with Python.
- The rule chain's commands show `dashboard` as `last_cmd_src`, because the RPC carries no source.
- CoreIOT's built-in "New alarm" notification also fires, so a hot event gives two web notifications.
- The hub OTA needs the `.bin` uploaded to CoreIOT; an external URL is not supported.
- The phone 🎤 needs the HTTPS page (`GATEWAY_HTTPS=1`). The stand-in voice needs internet.
