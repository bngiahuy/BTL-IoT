# Smart Home IoT System – Implementation Guide

**Platform:** ESP32-S3 (YoloUNO) + CoreIOT  
**Course:** Internet of Things – term project (semester 261)  
**Lecturer in charge:** Dr. Lê Trọng Nhân (trongnhanle@hcmut.edu.vn)

> **Scope of this document.** The whole team's reference: device setup, environment setup, CoreIOT configuration, per-factor requirements (T- and N-codes), the voice data pipeline, tests, evidence and schedule.
> **The hardware / firmware owner's own part and the handoff package are defined in section 0.** The voice model is trained by the model owner; the data path and the procedure are in section 7.11.

**Conventions used below**

| Marker | Meaning |
|---|---|
| **[CONFIRMED]** | Taken directly from the assignment file or the official YoloUNO pinout image |
| **[VERIFY]** | Assumption or value that was not confirmed. Check it on your hardware / account and write the result down |
| **[PROPOSED]** | Design decision or target made by the team. It can be changed |
| Code blocks | Starting points. The C++ skeletons have **not** been compiled against your exact toolchain or run on a board. The Python gateway was syntax-checked and its RPC and aggregation logic was unit-tested with stub modules, but it has **not** been run against a real CoreIOT server or the hub |

---

## Table of contents

0. Scope of the hardware / firmware owner and handoff package
1. Project summary and assignment rules
2. Scoring plan (T / N mapping)
3. System architecture and conventions
4. Hardware: inventory, pinout, wiring, bring-up tests
5. Development environment setup
6. CoreIOT setup
7. Feature specifications (what to build, how to accept it, what evidence to keep; 7.11 is the voice data pipeline)
8. Test and measurement plan
9. Evidence checklist and demo video script
10. Report and GitHub deliverables
11. Schedule, responsibilities, risks
12. Troubleshooting
- Appendix A: MQTT / API quick reference
- Appendix B: Open items to verify
- Appendix C: Starter references
- Appendix D: Requirement coverage and implementation status

---

## 0. Scope of the hardware / firmware owner and handoff package

This guide covers more than hardware: it also describes CoreIOT configuration, the PC gateway, voice-model training and the report, so that the whole team has one reference. The person who builds the hardware and the device firmware ("you" in this section) owns only part of it.

> **Role update.** The hardware owner has also taken over the whole voice part: recording, training and export (section 7.11). Wherever this guide says *model owner*, read *you*. The model-owner wording is kept so the work can be handed over again.

### 0.1 Your scope in one paragraph

**In scope:** everything physical; the firmware on both boards; the **device-side** communication with CoreIOT (connect, publish telemetry, answer RPC, receive OTA); the hub's local REST API; the voice **capture kit**; the voice model itself (data collection, training, export, section 7.11); and its integration on the hub.

**Out of scope (handed to others):** building the CoreIOT dashboard, rule chain and notification; creating and assigning OTA packages on CoreIOT; the PC gateway; assembling the final report and video (you supply the hardware parts and the evidence).

You are not asked to verify the CoreIOT host, port, permissions or menus. You only need the **host, port and access token** of your device from whoever manages CoreIOT. Everything beyond a basic connectivity test (section 6.3) belongs to the cloud owner.

### 0.2 Responsibility by factor

| Factor | You (hardware / firmware) | Others | Joint check |
|---|---|---|---|
| T06 | Node and hub firmware, ESP-NOW tests (M-02, M-03) | – | – |
| T07 | Hub web page and REST API (7.5) | Gateway owner consumes the API | – |
| T04 | Mic wiring, audio front-end, inference integration on the hub, thresholds | – (you train the model, 7.11) | M-07 to M-09 measured on the board |
| N02 | Voice → actuator path, feedback LED, recognition quality | – | Demo clip |
| T05 | Capture firmware, PC collection tool, recording sessions, training, export, evidence (7.11) | Teammates or friends lend their voices for the recording sessions | Dataset and model as described in 7.11 |
| T11 | Device publishes telemetry / attributes and answers RPC as in 6.4; proof with an MQTT client | Cloud owner: dashboard | A dashboard switch moves the real fan / light |
| T12 | Device answers `setFan` correctly and reports its state | Cloud owner: rule chain | Auto-fan scenario (M-06) |
| T13 | – | Cloud owner | – |
| T14 | OTA-capable firmware, partition table, version constants, `firmware-x.y.z.bin` files | Cloud owner: create the OTA package, assign it, watch its status | 3 update runs (M-11) |
| T08 / T10 | A stable hub and REST API | Gateway owner | M-14 |

### 0.3 Interfaces you must keep stable

Other people build on these. Change them only after telling the people who depend on them.

| Interface | Defined in | Used by |
|---|---|---|
| CoreIOT data contract (telemetry keys, attributes, RPC methods) | 6.4 | Cloud owner, gateway owner |
| Hub REST API | 7.5 | Gateway owner |
| Voice model contract (labels, audio format, delivery) | 7.7 and 7.11 | Model owner |
| OTA versioning (title, version, file names) | 7.8 | Cloud owner |
| Pin map `pins.h` | 4.3 | Anyone who helps with wiring |

### 0.4 What you need from others (inputs)

| Input | From | Needed by | If it is late |
|---|---|---|---|
| CoreIOT host, port and access tokens (hub; gateway device if used) | Whoever manages CoreIOT, or the lecturer | Week 1 | Develop with the mock paths and test with a local MQTT client: the message format does not depend on the server |
| Wi-Fi network (SSID, password) on the same LAN as the PC that runs the gateway | Team | Week 1 | Use a phone hotspot (fixed channel for demos) |
| Voices for the recording sessions (at least 3 different speakers) | Teammates, friends | Week 2 | Start with fewer speakers and add more later; the first model will just be weaker |
| A CoreIOT dashboard with switches, for joint tests | Cloud owner | Weeks 2–3 | Test RPC with an MQTT client |
| An OTA package on CoreIOT | Cloud owner | Week 4 | Prepare and verify the `.bin` files and the device code first |

### 0.5 Handoff package (your outputs)

| ID | Deliverable | Format / location | Recipient | Acceptance |
|---|---|---|---|---|
| D1 | Assembled hardware and wiring documentation | Photos, `pins.h`, pin table (4.3) in `docs/evidence/hardware/` | Everyone | Matches the real wiring |
| D2 | Bring-up results | Table in 4.5 filled in | Everyone | All six rows filled |
| D3 | Hub firmware source | `firmware/hub/` | Team | Builds with `pio run -e hub`; features of 7.1 to 7.7 work |
| D4 | Node firmware source | `firmware/node/` | Team | Sends ESP-NOW data and recovers its channel |
| D5 | Hub REST API description | `docs/hub-api.md` (from 7.5) with `curl` examples | Gateway owner | The `curl` examples work |
| D6 | CoreIOT device interface | Contract 6.4 plus proof (Latest telemetry screenshots, RPC log) | Cloud owner | Every key appears and every RPC method works from an MQTT client |
| D7 | OTA binaries | `firmware-1.0.0.bin`, `firmware-1.1.0.bin`, `firmware-1.2.0.bin` plus a version table (what changed in each) | Cloud owner | Each file boots when flashed over USB and fits the app slot |
| D8 | Voice capture kit | `env:capture` firmware, `tools/audio/serial_frames.py`, `tools/audio/collect.py`, short usage README | Model owner | Produces WAV files in the correct format (7.11) |
| D9 | Voice integration slot | `applyCommand`, mock path, `lib/` convention, `audio_frontend.h` | Model owner | Typing a label on the serial monitor drives the actuators |
| D10 | Measurements and evidence for your items | `docs/evidence/` and the table of section 8 | Report writer | Real numbers with data files |
| D11 | Draft hardware text for the report and the README hardware section | Markdown | Report writer | Covers hardware, wiring, firmware, tests |
| D12 | Trained voice model and its evidence | `smarthome_voice_vN.zip`, dataset statistics, training screenshots, confusion matrix | Report writer | Test accuracy and confusion matrix recorded (7.11.8) |

### 0.6 Handoff checklist (your scope is done when all are ticked)

- [ ] From a clean clone, the README is enough to flash the hub with `pio run -e hub -t upload`.
- [ ] `secrets.h.example` exists and no secrets are in Git.
- [ ] The hub's REST API answers; the `curl` examples were tested.
- [ ] The hub publishes every telemetry key of 6.4 and answers all four RPC methods (tested with an MQTT client).
- [ ] OTA binaries and the version table are delivered.
- [ ] The capture kit is delivered, with 10 sample WAV files recorded to prove it works.
- [ ] The mock voice path is demonstrated.
- [ ] `docs/evidence/` contains logs, clips and photos named by factor.

### 0.7 Measurements (section 8) by owner

| Owner | Measurements |
|---|---|
| You | M-01, M-02, M-03, M-07, M-08, M-09, M-10, M-12, M-13 |
| Joint | M-05 and M-11 (with the cloud owner) |
| Others | M-04 and M-06 (using your device logs), M-14 |

---

## 1. Project summary and assignment rules

### 1.1 Concept

A **voice- and dashboard-controlled smart room**:

- A wireless sensor node measures temperature and humidity and sends them to a hub (ESP-NOW).
- The hub controls a **light** and a **fan**. They can be switched by four paths: on-device voice commands (TinyML), the CoreIOT dashboard, a local web page on the hub, and CoreIOT RuleChain automation (fan turns on automatically when it is hot).
- The hub can be updated remotely (OTA).
- A PC **IoT gateway** aggregates data, gives a local monitoring UI, and bridges to CoreIOT.

This uses **both** connection models allowed by the assignment: the hub connects **directly** to CoreIOT, and the gateway adds the **gateway** model.

### 1.2 Assignment rules that drive the design **[CONFIRMED]**

| Item | Rule |
|---|---|
| Team | Up to 3 students |
| Mandatory platform | CoreIOT server and ESP32-S3 (YoloUNO) board |
| Topic | Self-proposed; features must be described in the report's Introduction |
| Integration | Several devices must work together. Direct model, gateway model, or both |
| Mapping | Every feature must be mapped to technology factors T01–T15 and N01–N07 |
| Score formula | **min(8; ΣTechnology) + Report (≤ 2) + min(1; ΣAdvanced)** = max 10 |
| Evidence | A factor counts only with evidence (images, logs, video, source code) in the report. A partly done factor gets partial credit |
| Individual score | May be adjusted by the work-allocation table and the oral exam |
| Deliverables | PDF report (`[ClassCode]_[GroupCode]_BaoCaoIoT.pdf`) with a **technology self-assessment table** and a **work allocation table**; GitHub repo (public or shared with lecturer) with `README.md` and meaningful commit history; demo video (recommended 5–10 min) showing each registered feature |
| Timeline | Register group: weeks 10–11. Proposal presentation (optional): weeks 12–13. Submit report + code + video on LMS: **week 16**. Late submission may lose points |
| Integrity | Cite all sources and sample projects (state what is inherited and what is new). AI tools are allowed but the **scope of use must be written in the report**, and every member must be able to explain their part |

---

## 2. Scoring plan (T / N mapping)

### 2.1 Selected factors **[PROPOSED]**

| Level | Code | Pts | Factor (from assignment) | How we implement it | Owner |
|---|---|---|---|---|---|
| Core | T11 | 1.0 | Template, dashboard, remote monitoring and control on CoreIOT | Dashboard with charts, switches, status, alarms | Cloud |
| Core | T12 | 1.0 | RuleChain for smart features | Auto fan on when temperature > threshold | Cloud |
| Core | T13 | 0.5 | Notification when data exceeds threshold | High-temperature alarm → notification | Cloud |
| Core | T07 | 1.0 | Web server on the device (self-implemented, display + local control) | Web page served by the hub | Hardware |
| Core | T06 | 1.5 | Wireless communication using ESP-NOW | Node (YoloUNO #2) → hub (YoloUNO #1) | Hardware |
| Core | T04 | 1.0 | Information inferred by AI (TinyML running on the device) | Keyword model runs on the hub's ESP32-S3 | Hardware + model owner |
| Core | T05 | 1.0 | Tool for data collection, training and exporting a TinyML model | Data-collection tool, training, exported model | **Model owner** (capture kit from Hardware) |
| Core | T14 | 2.0 | OTA firmware update for the device | Hub updated from CoreIOT | Hardware (device) + Cloud (package) |
| | | **9.0** | **Core total** (cap is 8, so 1.0 of buffer) | | |
| Buffer | T08 | 1.0 | IoT Gateway on PC: aggregate, send to CoreIOT, receive commands from CoreIOT, distribute locally | Python gateway | Gateway |
| Buffer | T10 | 1.0 | Monitoring and control UI on the local gateway | Flask page on the gateway | Gateway |
| | | **11.0** | Total with buffer | | |
| Bonus | N02 | 1.0 | Voice – Audio | Voice control of light and fan | Hardware + model owner |

Bonus is capped at 1.0 in total, so **only N02 is needed**.

### 2.2 Cumulative score by milestone

| Milestone | Added factors | Raw ΣT | Counted (cap 8) |
|---|---|---|---|
| M1 | T11, T12, T13, T07 | 3.5 | 3.5 |
| M2 | + T04, T05, T06 | 7.0 | 7.0 |
| M3 | + T14 | 9.0 | 8.0 |
| M4 | + T08, T10 | 11.0 | 8.0 |

Do the milestones in order. Stop adding features when M3 is stable and spend the time on measurements, the report and the demo video.

### 2.3 Not selected, and why

| Code | Reason |
|---|---|
| T01 (Tasmota I2C sensor) | Needs a third board. Tasmota occupies the whole firmware. DHT20 driver availability in Tasmota builds is uncertain. Only 0.5 pt |
| T02 (Modbus RS485) | Needs an RS485 sensor and a MAX485 module. Not owned |
| T03 (BLE sensor) | Running BLE with Wi-Fi, ESP-NOW, I2S and TinyML on one chip risks RAM and radio contention. ESP-NOW already gives the same 1.5 pts |
| T09 (AI on gateway) | Optional extra (section 7.10) |
| T15 (CoreIOT gateway synced with local gateway) | Meaning of "synchronised" is unclear. Ask the lecturer first (section 7.10) |
| N01, N03, N05, N06 | Not needed: bonus is already full with N02 |
| N04 (AI on device GPU) | ESP32-S3 has no GPU, and the bonus cap is already reached |
| N07 (self-hosted ThingsBoard) | Cheap fallback bonus if voice does not work well (section 7.10) |

### 2.4 Features mapped to factors (ready for report section 2)

| ID | Feature | Factors | Layer |
|---|---|---|---|
| F1 | Wireless room-climate sensing (node → hub) | T06 | Sensor + Communication |
| F2 | Voice control of light and fan, inference on the board | T04, T05, N02 | AI |
| F3 | Local monitoring and control web page on the hub | T07 | Communication / local UI |
| F4 | Cloud dashboard: monitor and control from anywhere | T11 | Cloud |
| F5 | Automation (auto fan) and alerts | T12, T13 | Cloud |
| F6 | Remote firmware update | T14 | Cloud + Device |
| F7 | PC gateway with local UI | T08, T10 | Gateway |

---

## 3. System architecture and conventions

### 3.1 Block diagram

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

### 3.2 Roles of the devices

| Device | Role | Connects to |
|---|---|---|
| YoloUNO #1 – **hub** | Voice recognition on the board, fan and light control, web server, OTA, ESP-NOW receiver, CoreIOT client | CoreIOT (MQTT), node (ESP-NOW), gateway (HTTP) |
| YoloUNO #2 – **node** | Reads DHT20, sends ESP-NOW packets. No Wi-Fi or CoreIOT connection needed | Hub (ESP-NOW) |
| PC – **gateway** | Polls the hub, aggregates, bridges to CoreIOT, local UI | Hub (HTTP), CoreIOT (MQTT) |
| CoreIOT | Dashboard, RuleChain, notifications, OTA repository | Hub, gateway |

### 3.3 Data flows

| Flow | Path | Protocol | Factor |
|---|---|---|---|
| Sensor reading | Node → hub | ESP-NOW | T06 |
| Telemetry | Hub → CoreIOT | MQTT | T11 |
| Dashboard control | CoreIOT → hub | MQTT RPC | T11 |
| Auto fan | CoreIOT RuleChain → hub | MQTT RPC | T12 |
| Alert | CoreIOT RuleChain → user | Notification | T13 |
| Voice command | Mic → hub (model) → actuator | I2S, on-device | T04, N02 |
| Local control | Browser → hub | HTTP | T07 |
| Firmware update | CoreIOT → hub | MQTT (OTA) | T14 |
| Aggregation | Hub → gateway → CoreIOT | HTTP, MQTT Gateway API | T08 |
| Gateway control | CoreIOT → gateway → hub | MQTT Gateway RPC, HTTP | T08 |

### 3.4 Naming conventions **[PROPOSED]**

| Thing | Name |
|---|---|
| Hub device on CoreIOT | `smarthome-hub` |
| Gateway device on CoreIOT (tick "Is gateway") | `smarthome-gateway` |
| Child device created by the gateway | `smarthome-room-1` |
| Hub mDNS name | `smarthome-hub.local` |
| Firmware title / version | `smarthome-hub` / `1.0.0`, `1.1.0`, ... |
| Actuators | `light`, `fan` |
| Voice labels (contract with model owner) | `bat_den`, `tat_den`, `bat_quat`, `tat_quat`, `noise`, `unknown` |

The ESP-NOW node is **not** a CoreIOT device. Its readings reach CoreIOT through the hub.

---

## 4. Hardware: inventory, pinout, wiring, bring-up tests

### 4.1 Inventory

| Item | Qty | Role | Notes |
|---|---|---|---|
| YoloUNO (ESP32-S3-WROOM-1) | 2 | Hub and node | Same board type: ESP-NOW works between two ESP32-S3 |
| DHT20 temperature/humidity sensor | 2 | Node sensor + 1 spare | **I2C** (address `0x38`), 3.3 V. Not the one-wire DHT11/DHT22: do **not** use the `DHT.h` library |
| INMP441 I2S MEMS microphone | 1 | Voice input | Confirmed by the team. Section 4.6 explains how to recognise this module |
| Mini fan | 1 | Actuator | **[VERIFY]** interface (4-pin cable / USB plug / bare wires) and voltage |
| 4-LED RGB module | 1 | "Light" actuator | **[VERIFY]** whether it is an addressable (WS2812-type, 1 signal pin) module |
| Mini relay module (pins G / V / SIG, load screw terminals) | 1 | Switches the fan if it needs switching | **[VERIFY]** supply voltage printed on the board (3.3 V vs 5 V), trigger level, terminal labels (COM / NO / NC) |
| 2-channel USB switch (kit) | 1 | Alternative switch for a USB fan | Optional |
| 4-pin signal cables, jumper wires (male-female), USB-C cables, 5 V USB charger (≥ 1 A) | | Wiring and power | |

Not used in this plan (available in the kit): IR receiver and remote, PIR, light sensor, LCD, soil sensor, servo, distance sensor, pump.

### 4.2 YoloUNO pin reference **[CONFIRMED from the official pinout image]**

| Arduino name | GPIO | Notes |
|---|---|---|
| D0 / RX | 44 | UART0 RX (U0RXD). Avoid for other uses |
| D1 / TX | 43 | UART0 TX (U0TXD). Avoid for other uses |
| D2 | 5 | Also on the `G 5V S` pin rows at the bottom |
| D3 | 6 | Port `D4 - D3` |
| D4 | 7 | Port `D4 - D3`. **Used for mic SCK** |
| D5 | 8 | Port `D6 - D5`. **Used for mic WS** |
| D6 | 9 | Port `D6 - D5`. **Used for mic SD** |
| D7 | 10 | Port `D8 - D7` |
| D8 | 17 | Port `D8 - D7` |
| D9 | 18 | Port `D10 - D9` |
| D10 | 21 | Port `D10 - D9` |
| D11 | 38 | Also on the bottom `G 5V S` rows |
| D12 | 47 | Also on the bottom `G 5V S` rows |
| D13 | 48 | Also on the bottom `G 5V S` rows |
| SDA / SCL | 11 / 12 | I2C. Also the four red I2C Grove ports (assumed one shared bus **[VERIFY]**) and header pins A4 / A5 |
| A0 – A3 | 1 – 4 | ADC1 channels. Prefer these for analog reads while Wi-Fi is on |
| Neopixel (onboard) | 45 | Strapping pin; used as the board's RGB status LED |
| BOOT | 0 | Strapping pin / BOOT button |
| Power pins | | 3.3 V, 5 V, VIN (6–12 V), GND |

**Pins to avoid for new wiring:** GPIO0, GPIO45 (strapping), GPIO43 / GPIO44 (UART0), and A4 / A5 if I2C is used (they share GPIO11 / GPIO12).  
Do not read ADC2 pins while Wi-Fi is active (ADC2 conflicts with Wi-Fi). **[VERIFY in the ESP32-S3 documentation if you ever need it]**

### 4.3 Wiring **[PROPOSED]**

Keep every pin in one header file (`pins.h`) so it can be changed in one place.

**Hub (YoloUNO #1)**

| Function | Signal | Hub pin | Notes |
|---|---|---|---|
| Mic (INMP441) | VDD | **3.3 V** | **Never 5 V**: the mic is a 3.3 V part |
| | GND and L/R | GND | L/R to GND selects the left channel |
| | SCK (BCLK) | GPIO7 (D4) | |
| | WS (LRCLK) | GPIO8 (D5) | |
| | SD (DOUT) | GPIO9 (D6) | |
| Fan control | SIG | GPIO17 **or** GPIO10 (port `D8 - D7`) | Record the real one in section 4.5 |
| Light (4-LED module) | SIG | GPIO21 **or** GPIO18 (port `D10 - D9`) | Record the real one in section 4.5 |
| Status LED | Onboard Neopixel | GPIO45 | Used for OTA version and voice feedback |

**Node (YoloUNO #2)**

| Function | Signal | Pin |
|---|---|---|
| DHT20 | VCC | 3.3 V |
| | GND | GND |
| | SDA | GPIO11 |
| | SCL | GPIO12 |

**Fan wiring options (choose the one that matches your fan)**

| Option | When | Wiring |
|---|---|---|
| A. Fan module with its own driver and 4-pin cable | Fan came as a module for the kit | Plug into the port; control through the signal pin. No relay needed |
| B. Fan switched by the mini relay | Fan is a bare DC fan or a USB fan with cut cable | Relay **G** to GND, **V** to the voltage printed on the relay board, **SIG** to the fan GPIO. Load side: fan supply + to **COM**, **NO** to fan +, fan − back to supply −. Join the grounds of the fan supply and the board |
| C. USB fan on the 2-channel USB switch | Fan has a USB plug | Plug fan into the switch output; control the switch input pin |

### 4.4 Power and safety rules

1. **No mains voltage (220 V) anywhere.** Use only the LED module and a 5 V DC fan. The relay's AC rating does not make mains safe for this project.
2. Join all grounds (board, relay, fan supply).
3. The mic is 3.3 V only. Use the 3.3 V pin, never 5 V.
4. A relay coil is a large load for the board's 3.3 V line while Wi-Fi is running. If the board resets whenever the relay closes, use a 5 V relay module or the USB switch instead, or power the fan from a separate 5 V supply.
5. The mini relay may have **no reverse-polarity protection**: read the printed labels before connecting power.
6. Power the fan from a separate 5 V USB charger when possible (≥ 1 A).
7. Unplug immediately if anything gets hot or smells burnt.

### 4.5 Bring-up tests (do these in week 1, before any integration)

Write one result per test in the table at the end.

**B1 – Board alive, flash size, MAC address**

```cpp
#include <Arduino.h>
#include <WiFi.h>

void setup() {
  Serial.begin(115200);
  delay(1500);
  WiFi.mode(WIFI_STA);
  Serial.printf("Chip: %s rev %d, cores %d\n", ESP.getChipModel(), ESP.getChipRevision(), ESP.getChipCores());
  Serial.printf("Flash: %u bytes, PSRAM: %u bytes\n", ESP.getFlashChipSize(), ESP.getPsramSize());
  Serial.printf("MAC (STA): %s\n", WiFi.macAddress().c_str());
}
void loop() {}
```

Run it on **both** boards. Write down the hub's MAC (needed by the node for ESP-NOW) and both flash sizes (needed for the OTA partition table, section 5.4).

**B2 – I2C scan and DHT20** (on the node, and on the spare DHT20 with the hub)

```cpp
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_AHTX0.h>

Adafruit_AHTX0 aht;
bool sensorOk = false;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(11, 12);                        // SDA = GPIO11, SCL = GPIO12
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) Serial.printf("I2C device at 0x%02X\n", a);
  }
  sensorOk = aht.begin();                    // DHT20 is AHT20-compatible
  Serial.println(sensorOk ? "Sensor OK" : "Sensor NOT found");
}

void loop() {
  if (sensorOk) {
    sensors_event_t hum, temp;
    aht.getEvent(&hum, &temp);
    Serial.printf("T = %.2f C   RH = %.1f %%\n", temp.temperature, hum.relative_humidity);
  }
  delay(2000);
}
```

Expected: address `0x38`, plausible readings. Breathe on the sensor: humidity must rise. If nothing is found, check wiring and try a 4.7 k–10 k pull-up on SDA and SCL. Read at most once per second.

**B3 – Microphone (I2S)**

```cpp
#include <Arduino.h>
#include <driver/i2s.h>

#define I2S_SCK 7
#define I2S_WS  8
#define I2S_SD  9

void setup() {
  Serial.begin(115200);
  delay(1500);
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  cfg.sample_rate = 16000;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;       // L/R pin tied to GND
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  cfg.dma_buf_count = 8;
  cfg.dma_buf_len = 256;
  i2s_driver_install(I2S_NUM_0, &cfg, 0, NULL);

  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = I2S_SCK;
  pins.ws_io_num = I2S_WS;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = I2S_SD;
  i2s_set_pin(I2S_NUM_0, &pins);
}

void loop() {
  static int32_t buf[256];
  size_t bytes = 0;
  i2s_read(I2S_NUM_0, buf, sizeof(buf), &bytes, portMAX_DELAY);
  int n = bytes / sizeof(int32_t);
  double acc = 0;
  for (int i = 0; i < n; i++) {
    int32_t s = buf[i] >> 14;                  // INMP441: 24-bit data in a 32-bit slot; same default as AUDIO_GAIN_SHIFT (7.11.3)
    acc += (double)s * s;
  }
  static int tick = 0;
  if (++tick % 6 == 0) Serial.println((int)sqrt(acc / (n ? n : 1)));
}
```

Expected: a small steady number in silence, a clearly larger number when you talk or clap near the mic. Always 0 → check SD / WS / SCK wiring and VDD. Constant huge value → check the L/R pin and wiring. If the mic is a different type (section 4.6), this test will not behave this way.

**B4 – Fan / relay**

```cpp
#include <Arduino.h>

const int pins[] = {17, 10};   // candidate control pins on port D8-D7

void setup() {
  Serial.begin(115200);
  for (int p : pins) pinMode(p, OUTPUT);
}

void loop() {
  for (int p : pins) {
    Serial.printf("GPIO%d: HIGH\n", p);
    digitalWrite(p, HIGH);
    delay(3000);
    digitalWrite(p, LOW);
    Serial.printf("GPIO%d: LOW\n", p);
    delay(2000);
  }
}
```

Watch which log line coincides with the fan running (or the relay clicking). That pin is the control pin. If the fan runs when the pin is `LOW`, the module is active-low: invert the logic in `pins.h`. If the board resets when the fan starts, see safety rule 4.

**B5 – Light module and onboard Neopixel**

```cpp
#include <Arduino.h>
#include <Adafruit_NeoPixel.h>

Adafruit_NeoPixel stripA(4, 21, NEO_GRB + NEO_KHZ800);   // candidate pin 21
Adafruit_NeoPixel stripB(4, 18, NEO_GRB + NEO_KHZ800);   // candidate pin 18
Adafruit_NeoPixel onboard(1, 45, NEO_GRB + NEO_KHZ800);  // onboard status LED

void fillAll(Adafruit_NeoPixel &s, uint32_t c) {
  for (int i = 0; i < s.numPixels(); i++) s.setPixelColor(i, c);
  s.show();
}

void setup() {
  Serial.begin(115200);
  stripA.begin(); stripB.begin(); onboard.begin();
  stripA.setBrightness(60); stripB.setBrightness(60); onboard.setBrightness(40);
}

void loop() {
  Serial.println("onboard: green");
  fillAll(onboard, onboard.Color(0, 255, 0)); delay(1500); fillAll(onboard, 0);
  Serial.println("pin 21: white");
  fillAll(stripA, stripA.Color(255, 255, 255)); delay(2000); fillAll(stripA, 0);
  Serial.println("pin 18: white");
  fillAll(stripB, stripB.Color(255, 255, 255)); delay(2000); fillAll(stripB, 0);
}
```

The log line that lights the 4-LED module is its signal pin. If it never lights, the module is probably not an addressable type: tell the team so the wiring (and possibly the need for a relay and resistors) can be redone.

**Bring-up results (fill in)**

| Test | Result | Value to record |
|---|---|---|
| B1 hub | | MAC = ____, flash = ____ MB, PSRAM = ____ |
| B1 node | | MAC = ____, flash = ____ MB |
| B2 DHT20 (node) | | address = ____, sample reading = ____ |
| B3 mic | | silence RMS = ____, speech RMS = ____ |
| B4 fan | | `FAN_PIN` = ____, active level = HIGH / LOW, board reset? yes / no |
| B5 light | | `LIGHT_PIN` = ____, color order OK? yes / no |

### 4.6 Recognising the right microphone module

**Status: the team confirmed the module is an INMP441.** This section is kept to help recognise the module and to avoid buying the wrong type as a spare.

The voice-keyword path (T04, T05, N02) needs **audio samples**, so it needs an **I2S MEMS microphone**.

| | INMP441 (suitable) | KY-037 / KY-038 / LM393 sound module (not suitable) |
|---|---|---|
| Pins | VDD, GND, SD, WS, SCK, L/R (6 pins) | VCC, GND, AO, DO (3–4 pins) |
| Parts | Tiny MEMS mic, no knob | Blue potentiometer, large electret mic |
| Output | Digital audio stream | A loudness level / threshold trigger |

If the module you have is the second kind, it can only detect "loud / quiet" (for example clap detection). It cannot support keyword recognition, so T04, T05 and N02 would be lost. Buy an INMP441 (and a spare) at once; in the meantime the phone-to-hub audio path in section 7.7 can serve as a fallback.

---

## 5. Development environment setup

### 5.1 Software to install

| Tool | Purpose | Notes |
|---|---|---|
| Visual Studio Code + **PlatformIO IDE** extension | Build and flash both boards | Chosen over Arduino IDE for pinned library and platform versions, multiple environments and easy OTA `.bin` output |
| Git + a GitHub account | Source control and delivery | Every member commits their own work (commit history is graded) |
| Python 3.10 or newer | Gateway, helper scripts | Use a virtual environment |
| MQTT test client (MQTTX, or `mosquitto_pub` / `mosquitto_sub`) | Test CoreIOT credentials without firmware | |
| USB serial driver if your OS does not detect the board | Flashing and serial monitor | Check that a COM / tty port appears when the board is plugged in **[VERIFY]** (the YoloUNO USB chip was not confirmed) |
| A modern browser | CoreIOT, hub web page, gateway UI | |
| Docker (optional) | Only for the N07 fallback | |

### 5.2 Repository layout **[PROPOSED]**

```
smarthome-iot/
├── README.md                     # install / configure / run (report section 6)
├── docs/
│   ├── IoT_SmartHome_Implementation_Guide.md
│   └── evidence/                 # screenshots, logs, video links, test data
├── firmware/
│   ├── common/                   # protocol.h (hub/node packet), audio_frontend.h (shared audio conversion)
│   ├── hub/                      # PlatformIO project (YoloUNO #1)
│   │   ├── platformio.ini
│   │   ├── include/{pins.h, secrets.h.example}
│   │   ├── src/
│   │   └── data/index.html       # web page served from LittleFS
│   └── node/                     # PlatformIO project (YoloUNO #2)
├── gateway/
│   ├── gateway.py
│   ├── requirements.txt
│   └── .env.example
├── coreiot/                      # exported dashboard JSON, rule chain JSON, screenshots
└── tools/                        # MQTT test scripts; tools/audio/ = collect.py, serial_frames.py
```

`.gitignore` must contain: `secrets.h`, `.env`, `.pio/`, `.venv/`, `__pycache__/`. **Never commit Wi-Fi passwords or CoreIOT tokens.**

### 5.3 PlatformIO configuration

`firmware/hub/platformio.ini`

```ini
[env:hub]
platform = espressif32@6.9.0        ; Arduino-ESP32 core 2.0.x. Keep it fixed (ESP-NOW callback signatures below match 2.0.x)
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200
board_build.filesystem = littlefs

; ---- set these after test B1 (section 4.5) and section 5.4 ----
board_upload.flash_size = 8MB
board_build.partitions = default_8MB.csv

build_flags =
  -I ../common
  -D CORE_DEBUG_LEVEL=1
  ; Add -D ARDUINO_USB_CDC_ON_BOOT=1 only if serial output needs the native USB port [VERIFY].
  ; Do NOT enable PSRAM settings unless you confirmed the module variant with test B1:
  ; a wrong memory_type can cause a boot loop.

lib_deps =
  thingsboard/ThingsBoard            ; pin the exact version after the first successful build (pio pkg list)
  bblanchon/ArduinoJson
  adafruit/Adafruit AHTX0            ; optional: DHT20 cross-check on the hub
  adafruit/Adafruit NeoPixel
  ; + the MQTT client library required by the ThingsBoard SDK version you pin (see its README and examples)
  ; + the exported voice model library supplied by the model owner (section 7.7)
```

A second environment, `capture`, is added to this file in section 7.11.4.

`firmware/node/platformio.ini`

```ini
[env:node]
platform = espressif32@6.9.0
board = esp32-s3-devkitc-1
framework = arduino
monitor_speed = 115200
build_flags = -I ../common
lib_deps =
  adafruit/Adafruit AHTX0
```

Pin the library versions you tested and do not upgrade in the middle of the project. Follow the examples that ship with the exact version of the ThingsBoard SDK you pin: class names changed between SDK versions.

### 5.4 Identify the module and choose the partition table

Run test B1 (section 4.5) and read the flash size.

| Flash size | Partition table | Approx. size per app slot | Consequence |
|---|---|---|---|
| 4 MB | `default.csv` | ≈ 1.3 MB | May be too small for Wi-Fi + MQTT + web + voice model |
| 8 MB | `default_8MB.csv` | ≈ 3.3 MB | Comfortable |
| 16 MB | `default_16MB.csv` | ≈ 6.5 MB | Comfortable |

OTA needs **two app slots** and a data partition for LittleFS. After every build look at the size report (`pio run`) and make sure the firmware fits well inside one slot. Do not enable PSRAM flags unless B1 shows `PSRAM > 0`.

### 5.5 Secrets

`firmware/hub/include/secrets.h.example` (copy to `secrets.h`, which is git-ignored)

```cpp
#pragma once
#define WIFI_SSID      "your-wifi-name"
#define WIFI_PASSWORD  "your-wifi-password"
#define COREIOT_HOST   "<host shown by CoreIOT>"
#define COREIOT_PORT   1883
#define DEVICE_TOKEN   "<access token of smarthome-hub>"
```

`gateway/.env.example`

```
COREIOT_HOST=<host shown by CoreIOT>
COREIOT_PORT=1883
GATEWAY_TOKEN=<access token of smarthome-gateway>
HUB_URL=http://smarthome-hub.local
CHILD_DEVICE_NAME=smarthome-room-1
```

### 5.6 First flash

1. Plug the board in with a USB-C data cable (some cables are charge-only).
2. Select the environment, then run `pio run -t upload` and `pio device monitor`.
3. If upload fails to connect: hold **BOOT**, press **RST** once, release **BOOT**, then upload again.
4. For the hub, the web files are uploaded separately with `pio run -t uploadfs`.

### 5.7 Gateway environment (PC)

```bash
cd gateway
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

`gateway/requirements.txt`

```
paho-mqtt>=2.0
flask
requests
```

Load the `.env` values into the environment (or export them by hand), then run `python gateway.py`. The UI is at `http://localhost:5000`; allow port 5000 in the firewall if you want to open it from a phone on the same Wi-Fi. The PC must be on the **same network** as the hub.

mDNS (`smarthome-hub.local`) is not resolved on every machine. If it fails, give the hub a DHCP reservation on the router and use its IP in `HUB_URL`.

---

## 6. CoreIOT setup

CoreIOT is the mandatory server. It follows the ThingsBoard model (devices with access tokens, device profiles, rule chains, dashboards, OTA packages, gateways). **[VERIFY]** the exact version and permissions of your CoreIOT account.

### 6.1 Account and connection parameters

1. Log in with the course account (ask the lecturer or the course forum if you do not have one).
2. Create the devices in 6.2. Open the device and use **Check connectivity** (or the equivalent dialog) to see the **MQTT host, port and example command** for your server. Write the host and port into `secrets.h` and `.env`. Do not guess them.
3. Use port 1883 for plain MQTT. Use the TLS port only if the server requires it (TLS uses much more RAM on the ESP32). **[VERIFY]**

### 6.2 Create the devices

| Device | Settings |
|---|---|
| `smarthome-hub` | New device profile `smarthome-hub-profile` (later: assign the rule chain and OTA package to this profile). Credentials: access token (copy it) |
| `smarthome-gateway` | Tick **Is gateway**. Access token (copy it) |

Child device `smarthome-room-1` is created automatically the first time the gateway connects it.

### 6.3 Test credentials before writing firmware

```bash
# Publish a fake reading as the hub
mosquitto_pub -d -q 1 -h <HOST> -p 1883 -t "v1/devices/me/telemetry" \
  -u "<HUB_ACCESS_TOKEN>" -m '{"temperature":25.5,"humidity":60}'

# Listen for RPC commands (then send one from the CoreIOT UI)
mosquitto_sub -d -q 1 -h <HOST> -p 1883 -t "v1/devices/me/rpc/request/+" \
  -u "<HUB_ACCESS_TOKEN>"
```

The username is the access token; there is no password. If the values show up under **Latest telemetry**, the account, host and token are correct.

### 6.4 Data model (contract between firmware, dashboard, rules and gateway) **[PROPOSED]**

**Telemetry (hub → CoreIOT), every 10 s and on change**

| Key | Type | Meaning |
|---|---|---|
| `temperature` | number (°C) | From the node via ESP-NOW |
| `humidity` | number (%) | From the node via ESP-NOW |
| `node_online` | boolean | `true` if a packet arrived in the last 30 s |
| `pkt_loss_pct` | number | ESP-NOW packet loss over the last 100 packets |
| `light` | boolean | Light state |
| `fan` | boolean | Fan state |
| `last_cmd` | string | Last voice label, e.g. `bat_quat` |
| `last_cmd_conf` | number 0–1 | Confidence of the last voice command |
| `last_cmd_src` | string | `voice`, `dashboard`, `web`, `rule`, `gateway` |
| `wifi_rssi` | number (dBm) | Hub Wi-Fi signal |
| `uptime_s` | number | Seconds since boot |

**Attributes**

| Scope | Key | Meaning |
|---|---|---|
| Client | `fw_version`, `model_version`, `ip`, `mac` | Reported by the hub |
| Shared | `tempThreshold` (default 30) | °C, set from the dashboard |
| Shared | `tempHysteresis` (default 2) | °C below the threshold before auto-off |
| Shared | `autoFan` (default true) | Enables the automatic rule |
| Shared | `kwsThreshold` (default 0.65) | Minimum confidence to act on a voice command |

**RPC methods (CoreIOT → hub)**

| Method | Params | Reply |
|---|---|---|
| `setFan` | `true` / `false` | `{"fan": <bool>}` |
| `setLight` | `true` / `false` | `{"light": <bool>}` |
| `getFan` | none | `true` / `false` |
| `getLight` | none | `true` / `false` |

Keep the key names exactly as above everywhere (firmware, dashboard, rule chain, gateway). A typo in one place is the most common reason a widget stays empty.

---

## 7. Feature specifications

Each feature lists: **Requirement → Design → Steps → Acceptance → Evidence**. A feature is "done" only when its acceptance criteria pass **and** the evidence is saved in `docs/evidence/`.

### 7.1 Hub firmware architecture (shared by all hub features)

**Modules**

| Module | Responsibility |
|---|---|
| `pins.h` / `config` | All pins, thresholds, firmware title/version, timing constants |
| `actuators` | The **only** code that drives the fan and light (`setDevice`) |
| `sensors_rx` | ESP-NOW receive queue, loss statistics, node-online flag |
| `cloud` | Wi-Fi, CoreIOT MQTT client, telemetry, attributes, RPC, OTA |
| `web` | HTTP server and REST API (T07) |
| `kws` | Microphone capture and on-device inference (T04, N02) |
| `status_led` | Onboard Neopixel feedback |

**Design rules**

1. **One control entry point.** Every path (voice, CoreIOT RPC, web page, gateway) ends in the same function. This keeps the logic small and every path testable on its own.
2. **Last command wins.** Automatic rules live only in CoreIOT (section 7.3), so a manual "fan off" is not overridden until the alarm clears.
3. **Never block the audio task on the network.** Exchange data through FreeRTOS queues or shared state with short critical sections. Decide on core assignment by measurement.
4. **Reconnect everything.** Wi-Fi and MQTT reconnect with back-off; the web server and voice keep working while the cloud is down.
5. **Telemetry cadence:** every 10 s, plus immediately after any actuator change.
6. **Serial log tags:** `[WIFI]`, `[MQTT]`, `[RPC]`, `[NOW]`, `[KWS]`, `[WEB]`, `[OTA]` (these logs are evidence).

`include/pins.h`

```cpp
#pragma once
// Fill in the real values after bring-up tests B4 and B5 (section 4.5).
#define PIN_I2S_SCK    7
#define PIN_I2S_WS     8
#define PIN_I2S_SD     9
#define PIN_FAN        17      // or 10: use the tested pin
#define FAN_ACTIVE     HIGH    // HIGH or LOW from test B4
#define PIN_LIGHT      21      // or 18: use the tested pin
#define LIGHT_PIXELS   4
#define PIN_STATUS_LED 45      // onboard Neopixel
#define FW_TITLE       "smarthome-hub"
#define FW_VERSION     "1.0.0"
```

Central control skeleton

```cpp
enum Device { DEV_FAN, DEV_LIGHT };
enum Source { SRC_VOICE, SRC_DASHBOARD, SRC_WEB, SRC_RULE, SRC_GATEWAY };

bool setDevice(Device d, bool on, Source src) {
  if (d == DEV_FAN) digitalWrite(PIN_FAN, on ? FAN_ACTIVE : !FAN_ACTIVE);
  if (d == DEV_LIGHT) { /* fill the 4 pixels white, or clear them */ }
  /* update shared state: fan/light, last source */
  /* set a flag so the cloud task publishes telemetry immediately */
  Serial.printf("[ACT] device=%d on=%d src=%d\n", d, on, src);
  return true;
}

// Voice labels -> actions (section 7.7)
void applyCommand(const char *label, float confidence) {
  if (confidence < kwsThreshold) return;
  if      (!strcmp(label, "bat_den"))  setDevice(DEV_LIGHT, true,  SRC_VOICE);
  else if (!strcmp(label, "tat_den"))  setDevice(DEV_LIGHT, false, SRC_VOICE);
  else if (!strcmp(label, "bat_quat")) setDevice(DEV_FAN,   true,  SRC_VOICE);
  else if (!strcmp(label, "tat_quat")) setDevice(DEV_FAN,   false, SRC_VOICE);
  /* remember label and confidence for telemetry (last_cmd, last_cmd_conf) */
}
```

If the light module turns out not to be an addressable type, replace the pixel code with a plain GPIO or a relay in `setDevice`; nothing else changes.

---

### 7.2 T11 – CoreIOT dashboard (1.0 pt)

**Requirement:** use a template to develop the application, design a dashboard, monitor and control remotely.

**Template note:** the assignment encourages building on CoreIOT sample projects. Identify which CoreIOT template or sample you start from, record it, and state in the report what is inherited and what the team added. **[VERIFY with the lecturer which templates exist.]**

**Design:** one dashboard `Smart Home` bound to `smarthome-hub`.

| Widget | Data | Purpose |
|---|---|---|
| Value cards (2) | `temperature`, `humidity` | Current values |
| Time-series chart | `temperature`, `humidity` (last 1 h / 24 h) | History |
| Switch control (2) | RPC `setFan` / `getFan`, `setLight` / `getLight` | Remote control. In widget settings set the **get-value** and **set-value** method names to these |
| Status indicators | `node_online`, `fan`, `light`, `wifi_rssi` | Health |
| Text card | `last_cmd`, `last_cmd_conf`, `last_cmd_src`, `fw_version` | Voice feedback and firmware version |
| Update-attribute control | shared `tempThreshold`, `autoFan` | Change the threshold without reflashing |
| Alarm table | alarms of the device | Shows `HighTemperature` events (section 7.3) |

**Steps**

1. Complete 6.2 and 6.3 so the hub device receives data.
2. Create the dashboard and add the widgets above.
3. Build the telemetry publisher and RPC handler in the hub firmware (SDK telemetry and RPC examples are the base).
4. Export the dashboard JSON into `coreiot/` (backup and evidence).

**Acceptance**

- Values update within about 10 s (or immediately on a change).
- Pressing a switch changes the real fan or light, and the switch reflects the true state after a page reload.
- Changing `tempThreshold` on the dashboard changes the behaviour in 7.3 without reflashing.

**Evidence:** dashboard screenshots (normal state and alarm state); a short clip pressing the switches with the real device in frame; the exported JSON.

---

### 7.3 T12 – RuleChain (1.0 pt)

**Requirement:** use a RuleChain to develop a smart feature.

**Feature:** *automatic fan.* When the temperature exceeds the threshold and `autoFan` is true, turn the fan on; when it falls below `threshold − hysteresis`, turn it off.

**Design (event-based, avoids sending the command on every reading)**

```
Input → Message Type Switch
          └─ Post telemetry → Originator attributes (shared: tempThreshold, tempHysteresis, autoFan)
                 ├─ Script filter: temperature > threshold AND autoFan
                 │      └─ Create alarm "HighTemperature" (MAJOR)
                 │             └─ [Alarm Created] → Script transform → RPC call request {method:"setFan", params:true}
                 │                              └→ (notification, section 7.4)
                 └─ Script filter: temperature < threshold − hysteresis
                        └─ Clear alarm "HighTemperature"
                               └─ [Alarm Cleared] → Script transform → RPC call request {method:"setFan", params:false}
```

**Steps**

1. Create a rule chain `SmartHome-Rules` and build the flow with the node types above. **[VERIFY]** node names and attribute prefixes in metadata (for example `shared_tempThreshold`) vary slightly between ThingsBoard versions: check in the node's debug output.
2. Attach the rule chain to `smarthome-hub-profile` (or to the device profile you created), or link it from the root chain. If you cannot edit rule chains with your account, ask the lecturer.
3. Enable **debug mode** on the nodes while testing, then turn it off.
4. Export the rule chain JSON into `coreiot/`.

**Why event-based:** the alarm node emits "Created" only once per episode, so the fan command is sent once, not on every telemetry message. A manual "fan off" during a hot spell is **not** overridden until the alarm clears: this is the "last command wins" rule.

**Acceptance:** warm the DHT20 (hand, hairdryer on low, warm cup) above the threshold: the fan turns on by itself within a few seconds and an alarm appears. Cool it: the fan turns off and the alarm clears. Disable `autoFan`: nothing happens.

**Evidence:** rule chain screenshot, device log lines `[RPC] setFan true`, a clip of the temperature rising and the fan starting, alarm list screenshot.

---

### 7.4 T13 – Notification (0.5 pt)

**Requirement:** send a notification when data exceeds a threshold.

**Option A (preferred, if your CoreIOT version has a Notification center):** create a recipient (your user), a template ("High temperature: {alarmOriginatorName} …"), and a rule triggered by alarm type `HighTemperature` on **creation**, with the Web delivery method (add Email or mobile if configured).

**Option B (fallback):** in the rule chain, after "Alarm Created", add a `Send email` node, or a `REST API call` node to a messaging bot API (for example a Telegram bot) with a message built from the alarm. Keep the bot token out of Git.

**Acceptance:** the notification arrives once per high-temperature episode, not repeatedly.

**Evidence:** screenshot of the notification (with time), matching the alarm time on the dashboard.

---

### 7.5 T07 – Web server on the device (1.0 pt)

**Requirement:** a self-implemented web server on the device that shows data and controls locally.

**Design**

| Endpoint | Method | Body / reply |
|---|---|---|
| `/` | GET | Page `data/index.html` (LittleFS) |
| `/api/status` | GET | `{"temperature":25.3,"humidity":61.2,"node_online":true,"light":false,"fan":true,"last_cmd":"bat_quat","last_cmd_conf":0.91,"last_cmd_src":"voice","fw_version":"1.0.0","uptime_s":1234,"wifi_rssi":-55,"pkt_loss_pct":1.2}` |
| `/api/fan` | POST | `{"on":true}` → `{"fan":true}` |
| `/api/light` | POST | `{"on":true}` → `{"light":true}` |
| `/api/info` | GET | MAC, IP, Wi-Fi channel, heap, flash size (useful for debugging) |

The page polls `/api/status` every 2 s with `fetch` and has buttons for fan and light. The gateway (section 7.9) uses the same REST API.

**Skeleton (built-in `WebServer`; ArduinoJson 7 style)**

```cpp
#include <WebServer.h>
#include <LittleFS.h>
#include <ESPmDNS.h>
#include <ArduinoJson.h>

WebServer server(80);

void handleStatus() {
  JsonDocument doc;
  doc["temperature"] = /* state.temperature */ 0.0;
  doc["humidity"]    = /* state.humidity */ 0.0;
  doc["node_online"] = /* state.nodeOnline */ false;
  doc["light"]       = /* state.light */ false;
  doc["fan"]         = /* state.fan */ false;
  doc["fw_version"]  = FW_VERSION;
  String out;
  serializeJson(doc, out);
  server.send(200, "application/json", out);
}

void handleSet(Device d) {
  JsonDocument doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"error\":\"bad json\"}");
    return;
  }
  bool on = doc["on"] | false;
  setDevice(d, on, SRC_WEB);
  server.send(200, "application/json", on ? "{\"on\":true}" : "{\"on\":false}");
}

void setupWeb() {
  LittleFS.begin(true);
  MDNS.begin("smarthome-hub");
  server.on("/api/status", HTTP_GET, handleStatus);
  server.on("/api/fan",   HTTP_POST, [] { handleSet(DEV_FAN); });
  server.on("/api/light", HTTP_POST, [] { handleSet(DEV_LIGHT); });
  server.serveStatic("/", LittleFS, "/index.html");
  server.begin();
}
// in loop(): server.handleClient();
```

Minimal `data/index.html`

```html
<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Smart Home Hub</title></head>
<body style="font-family:sans-serif;max-width:480px;margin:1rem auto">
<h2>Smart Home Hub</h2><pre id="s">loading...</pre>
<button onclick="set('fan',true)">Fan ON</button><button onclick="set('fan',false)">Fan OFF</button>
<button onclick="set('light',true)">Light ON</button><button onclick="set('light',false)">Light OFF</button>
<script>
async function load(){ document.getElementById('s').textContent =
  JSON.stringify(await (await fetch('/api/status')).json(), null, 2); }
async function set(d,on){ await fetch('/api/'+d,{method:'POST',body:JSON.stringify({on})}); load(); }
load(); setInterval(load, 2000);
</script></body></html>
```

Optional: if Wi-Fi does not connect within about 20 s, start a soft AP (`SmartHome-Hub`) so the page is still reachable. Keep in mind that this changes the radio channel behaviour used by ESP-NOW.

**Steps:** put the page in `firmware/hub/data/`, upload with `pio run -t uploadfs`, then flash the firmware.

**Acceptance:** from a phone on the same Wi-Fi, open `http://smarthome-hub.local` (or the IP): values refresh, buttons switch the real devices. **Disconnect the router's Internet uplink (or the CoreIOT credentials)**: the page still works.

**Evidence:** phone screenshot and clip showing control; log lines `[WEB]`; a note proving the test was done without Internet.

---

### 7.6 T06 – ESP-NOW (1.5 pts)

**Requirement:** wireless communication using ESP-NOW.

**Design**

- **Node** reads the DHT20 every 5 s and sends a small packet to the hub's MAC.
- **Hub** receives, validates, counts losses and publishes the values to CoreIOT and the web API.
- The hub is connected to the router, so its radio stays on the **router's Wi-Fi channel**. The node must use **the same channel**. The node therefore scans channels when it cannot reach the hub and stores the working channel in flash.

`firmware/common/protocol.h`

```cpp
#pragma once
#include <stdint.h>

enum MsgType : uint8_t { MSG_HELLO = 1, MSG_SENSOR = 2 };

struct __attribute__((packed)) NodePacket {
  uint8_t  type;       // MsgType
  uint8_t  nodeId;
  uint16_t seq;        // increments on every packet (used for loss statistics)
  int16_t  tempX100;   // temperature * 100
  uint16_t humX100;    // humidity * 100
  uint8_t  flags;      // bit0: sensor read error
};
```

Node firmware skeleton (Arduino-ESP32 core 2.0.x callback signatures)

```cpp
#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <Preferences.h>
#include <Wire.h>
#include <Adafruit_AHTX0.h>
#include "protocol.h"

// Hub STA MAC from test B1
static const uint8_t HUB_MAC[6] = {0xAA, 0xBB, 0xCC, 0xDD, 0xEE, 0xFF};   // TODO: replace
static const uint8_t  NODE_ID = 1;
static const uint32_t SEND_PERIOD_MS = 5000;

Adafruit_AHTX0 aht;
Preferences prefs;
volatile bool sendDone = false, sendOk = false;
uint16_t seq = 0;
uint8_t failCount = 0;

void onSent(const uint8_t *mac, esp_now_send_status_t status) {
  sendOk = (status == ESP_NOW_SEND_SUCCESS);   // success = the hub acknowledged
  sendDone = true;
}

void setChannel(uint8_t ch) {
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_channel(ch, WIFI_SECOND_CHAN_NONE);
  esp_wifi_set_promiscuous(false);
}

bool sendPacket(const NodePacket &p) {
  sendDone = false;
  if (esp_now_send(HUB_MAC, (const uint8_t *)&p, sizeof(p)) != ESP_OK) return false;
  uint32_t t0 = millis();
  while (!sendDone && millis() - t0 < 100) delay(1);
  return sendDone && sendOk;
}

bool findHubChannel() {                          // scan 1..13 until the hub acknowledges
  NodePacket hello = {};
  hello.type = MSG_HELLO;
  hello.nodeId = NODE_ID;
  for (uint8_t ch = 1; ch <= 13; ch++) {
    setChannel(ch);
    for (int i = 0; i < 3; i++) {
      hello.seq = seq++;
      if (sendPacket(hello)) { prefs.putUChar("ch", ch); return true; }
    }
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(11, 12);
  aht.begin();
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_now_init();
  esp_now_register_send_cb(onSent);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, HUB_MAC, 6);
  peer.channel = 0;                              // 0 = current channel
  peer.encrypt = false;
  esp_now_add_peer(&peer);
  prefs.begin("node", false);
  setChannel(prefs.getUChar("ch", 1));
}

void loop() {
  static uint32_t last = 0;
  if (millis() - last < SEND_PERIOD_MS) return;
  last = millis();

  sensors_event_t hum, temp;
  NodePacket p = {};
  p.type = MSG_SENSOR;
  p.nodeId = NODE_ID;
  p.seq = seq++;
  if (aht.getEvent(&hum, &temp)) {
    p.tempX100 = (int16_t)lroundf(temp.temperature * 100);
    p.humX100  = (uint16_t)lroundf(hum.relative_humidity * 100);
  } else {
    p.flags |= 0x01;
  }

  if (sendPacket(p)) {
    failCount = 0;
  } else if (++failCount >= 3) {                 // hub unreachable: rescan channels
    Serial.println("[NOW] hub lost, scanning channels");
    findHubChannel();
    failCount = 0;
  }
}
```

Hub receiver skeleton

```cpp
#include <esp_now.h>
#include "protocol.h"

static QueueHandle_t nodeQueue;

void onEspNowRecv(const uint8_t *mac, const uint8_t *data, int len) {
  if (len != sizeof(NodePacket)) return;
  NodePacket p;
  memcpy(&p, data, sizeof(p));
  xQueueSend(nodeQueue, &p, 0);          // do not do heavy work in this callback
}

void setupEspNow() {
  nodeQueue = xQueueCreate(16, sizeof(NodePacket));
  // Wi-Fi must already be in STA mode and connected, so the radio sits on the router's channel
  if (esp_now_init() != ESP_OK) { Serial.println("[NOW] init failed"); return; }
  esp_now_register_recv_cb(onEspNowRecv);
  Serial.printf("[NOW] ready, Wi-Fi channel %d\n", WiFi.channel());
}

// call from the main loop
void processNodePackets() {
  NodePacket p;
  while (xQueueReceive(nodeQueue, &p, 0) == pdTRUE) {
    /* loss statistics from gaps in p.seq (handle uint16 wrap-around) */
    /* if (p.type == MSG_SENSOR && !(p.flags & 1)) {
         state.temperature = p.tempX100 / 100.0f; state.humidity = p.humX100 / 100.0f; } */
    /* state.lastNodeMs = millis(); node_online = true */
  }
  /* node_online = false if no packet for more than 30 s */
}
```

If you later move to Arduino-ESP32 core 3.x, the ESP-NOW callback signatures change: adapt them to that version's headers.

**Acceptance**

- The hub shows new values every 5 s and `node_online` becomes false about 30 s after the node is unplugged.
- Changing the router channel (or moving to a phone hotspot) and restarting the node: the node finds the new channel by itself.
- Packet loss at 1, 3, 5 and 10 m is measured (section 8).

**Evidence:** serial logs of both boards; a clip of unplugging the node; loss table by distance.

---

### 7.7 T04, T05 and N02 – Voice commands on the board (hub side)

The voice model is trained by the model owner; the full data path and the training procedure are in **section 7.11**. This section defines the interface and the hub's responsibilities.

#### Contract with the model owner **[PROPOSED]**

| Item | Value (change only together) |
|---|---|
| Audio format | 16 kHz, mono, 16-bit samples, 1 s window |
| Labels | `bat_den`, `tat_den`, `bat_quat`, `tat_quat`, `noise`, `unknown` |
| Model delivery | Exported Arduino library (zip) with the label list, model version and notes |
| Notes expected with each version | window length, recommended confidence threshold, model size, measured inference time, RAM needed |
| Cadence | v1 at the end of week 2, v2 in week 3, frozen at the start of week 4 |

| Hardware owner provides | Model owner provides |
|---|---|
| Wired hub with the real microphone | Library v1, v2 (zip) and notes |
| Capture firmware and data format (below) | Dataset statistics, accuracy, confusion matrix for the report |
| Flash and RAM headroom of the board | Evidence for T05 (below) |
| List of mistakes seen on the board (what was said, what was recognised, noise present or not) | Retrained version using those cases |

#### T05 evidence the model owner must hand over for the report

A data-collection tool (script or page), dataset size per label and number of speakers, a training screenshot or log with accuracy and confusion matrix, and the exported model file. The assignment's T05 reads "tool for data collection, training and exporting a TinyML model": ask the lecturer whether using a hosted training tool satisfies it. **[VERIFY]**

#### Hub integration

1. Microphone capture task: I2S as in test B3, 16 kHz, convert to 16-bit mono as the model expects.
2. If the model comes from Edge Impulse, start from the continuous-microphone example in the exported Arduino library and replace its I2S setup with the pins and settings of section 4.
3. On each result: if the best label is not `noise` or `unknown` and its confidence is at least `kwsThreshold` (shared attribute, default 0.65), call `applyCommand(label, confidence)`.
4. **Cool-down** of about 1.5 s after an accepted command to avoid double triggering.
5. Feedback: flash the onboard Neopixel once on an accepted command (a different color for rejected / low confidence).
6. Publish `last_cmd`, `last_cmd_conf`, `last_cmd_src = "voice"` in telemetry. Print `[KWS] label=... conf=...` on serial.
7. **Mock path while waiting for the model:** typing `bat_den` into the serial monitor, or pressing the BOOT button, calls `applyCommand` exactly as the model will. Everything downstream (relay, web, cloud) can then be finished and tested before the model arrives. When the model arrives, only the call site changes.

#### Capture firmware for the dataset (hardware-side deliverable)

Specified and implemented in section 7.11 (capture firmware `env:capture`, USB serial stream, PC tool `collect.py`). Record with the fan and light in their normal states so the noise is realistic.

#### Fallback if the I2S microphone is not usable

A phone can capture audio and send it to the hub (recognition still runs on the hub, so T04 is kept). Caveat: browsers allow microphone access only on secure pages (HTTPS or localhost), so a plain `http://<hub-ip>` page is blocked. You would need an HTTPS page with a self-signed certificate on the hub or a browser flag on the phone: test with a small page first. If recognition runs on the phone or PC instead of the hub, T04 and T05 are **not** satisfied.

**Acceptance (N02 and T04)**

- Each of the four commands works from 1 m in a quiet room, and still works with the fan running (record the success rate, section 8).
- Noise and unrelated speech rarely trigger an action.
- The command → actuator delay is measured.

**Evidence:** a clip (video and sound) of the four commands with serial logs visible; the measurement table; the model library version used.

---

### 7.8 T14 – OTA firmware update (2.0 pts)

**Requirement:** firmware update over the air for the device.

**How CoreIOT/ThingsBoard OTA works (conceptually):** you upload a firmware package (title + version + file) to the OTA repository, assign it to a device or device profile, and the device is notified through shared attributes (`fw_title`, `fw_version`, size, checksum). The device downloads the file over MQTT in chunks, verifies it, reboots, and reports its new version and OTA state. The ThingsBoard Arduino SDK includes an ESP32 OTA-over-MQTT example: use it as the base and follow the examples that match your pinned SDK version.

**Steps**

1. Choose the partition table with two app slots (section 5.4). Flash the hub once over USB with this table.
2. Build the firmware with `FW_TITLE = "smarthome-hub"` and `FW_VERSION = "1.0.0"` and flash it. Confirm `fw_version` shows on the dashboard.
3. Make a visible change for version 1.1.0: for example set the onboard Neopixel to a different color at boot and change the version string.
4. Build and take the file `firmware/hub/.pio/build/hub/firmware.bin`.
5. In CoreIOT, create an OTA package: title `smarthome-hub`, version `1.1.0`, type firmware, upload the `.bin`. Assign it to the device or the device profile.
6. Watch the device state go through downloading → verifying → updating → updated. The device reboots into 1.1.0.
7. Repeat with 1.2.0 to prove it is repeatable.

**Hub implementation notes**

- Use the SDK's OTA support; increase the MQTT buffer and chunk size as the SDK example describes (large images will not fit the default).
- Do not run the audio task during the download if memory is tight (pause it for the OTA duration), and keep the relay state safe during reboot.
- Report `fw_version` as a client attribute and in telemetry.
- Keep USB-flashing available as the recovery path.

**Risks:** wrong partition table (OTA fails to start), firmware too large for the slot, TLS RAM use if you enable TLS, power loss during update.

**Acceptance:** 3 successful OTA runs, device reports the new version each time and keeps working (voice, web, cloud).

**Evidence:** screenshots of the OTA package and its status; serial log of the update; a clip showing the visible change (Neopixel color) and the version on the dashboard before and after.

---

### 7.9 T08 and T10 – PC IoT gateway and local UI (1.0 + 1.0 pts)

**Requirement (T08):** a gateway on a PC that aggregates data, sends it to CoreIOT, receives control commands from CoreIOT and distributes them to the local devices.  
**Requirement (T10):** a monitoring and control interface on the local gateway.

**Design**

- The hub already connects **directly** to CoreIOT (full telemetry, RPC, OTA, rule chain). The gateway adds the **gateway model**: it polls the hub's REST API (section 7.5), aggregates the data (1-minute averages and maxima plus the last fan/light state), and publishes it as a **child device** `smarthome-room-1` using the ThingsBoard Gateway MQTT API.
- Commands sent from CoreIOT to the child device (`setFan`, `setLight`, `getFan`, `getLight`) arrive at the gateway, which relays them to the hub through `/api/fan` and `/api/light` and answers the RPC.
- The local UI (Flask page) shows the latest values, a chart and control buttons.
- The hub therefore appears **twice** in CoreIOT (`smarthome-hub` direct, `smarthome-room-1` through the gateway). This is deliberate: it demonstrates both connection models. Confirm with the lecturer that this combination is acceptable for T08. **[VERIFY]**

**Setup steps**

1. Create the `smarthome-gateway` device with **Is gateway** ticked and copy its access token (section 6.2).
2. Prepare the Python environment and `.env` (section 5.7).
3. Make sure the PC reaches the hub: open `http://smarthome-hub.local/api/status` (or the IP) in a browser.
4. Run `python gateway.py`. After about a minute the child device `smarthome-room-1` appears in CoreIOT with averaged telemetry.
5. Add a switch widget bound to `smarthome-room-1` (methods `setFan` / `getFan`) and test it.
6. Open `http://localhost:5000` for the local UI.

`gateway/gateway.py`

```python
"""
gateway.py - Smart-home IoT gateway (T08 + T10)

- Polls the YoloUNO hub over HTTP (hub web server, T07)
- Aggregates readings and bridges them to CoreIOT with the ThingsBoard Gateway MQTT API
- Relays RPC commands from CoreIOT back to the hub
- Serves a small local monitoring/control UI (T10)

Environment variables: COREIOT_HOST, GATEWAY_TOKEN (required);
COREIOT_PORT, HUB_URL, CHILD_DEVICE_NAME (optional).
"""
import json
import os
import threading
import time
from collections import deque

import paho.mqtt.client as mqtt
import requests
from flask import Flask, jsonify, render_template_string, request

HUB_URL = os.getenv("HUB_URL", "http://smarthome-hub.local")
COREIOT_HOST = os.environ["COREIOT_HOST"]
COREIOT_PORT = int(os.getenv("COREIOT_PORT", "1883"))
GATEWAY_TOKEN = os.environ["GATEWAY_TOKEN"]
CHILD_NAME = os.getenv("CHILD_DEVICE_NAME", "smarthome-room-1")
POLL_SEC = 5          # how often the hub is polled
PUBLISH_SEC = 60      # how often aggregated data is sent to CoreIOT

lock = threading.Lock()
history = deque(maxlen=720)   # about 1 hour of samples at 5 s
latest = {"online": False}
pending = []                  # samples collected since the last publish


# ---------------------------------------------------------------- hub access
def hub_get_status():
    r = requests.get(f"{HUB_URL}/api/status", timeout=3)
    r.raise_for_status()
    return r.json()


def hub_set(device, on):
    """device is 'fan' or 'light'."""
    r = requests.post(f"{HUB_URL}/api/{device}", json={"on": bool(on)}, timeout=3)
    r.raise_for_status()
    return r.json()


def poll_loop():
    while True:
        try:
            s = hub_get_status()
            s["ts"] = int(time.time() * 1000)
            with lock:
                latest.clear()
                latest.update(s)
                latest["online"] = True
                history.append(s)
                pending.append(s)
        except Exception as exc:  # hub unreachable
            with lock:
                latest["online"] = False
            print("poll error:", exc)
        time.sleep(POLL_SEC)


# ------------------------------------------------------------ CoreIOT bridge
def on_connect(client, userdata, flags, reason_code, properties):
    print("CoreIOT connected:", reason_code)
    client.subscribe("v1/gateway/rpc", qos=1)
    client.publish("v1/gateway/connect", json.dumps({"device": CHILD_NAME}), qos=1)


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        data = payload["data"]
        method, params, rpc_id = data["method"], data.get("params"), data["id"]
        ok = True
        if method in ("setFan", "setLight"):
            hub_set("fan" if method == "setFan" else "light", params)
        elif method in ("getFan", "getLight"):
            with lock:
                params = bool(latest.get("fan" if method == "getFan" else "light"))
        else:
            ok = False
        reply = {"device": payload["device"], "id": rpc_id,
                 "data": {"success": ok, "value": params}}
    except Exception as exc:
        print("RPC error:", exc)
        reply = {"device": CHILD_NAME, "id": 0, "data": {"success": False}}
    client.publish("v1/gateway/rpc", json.dumps(reply), qos=1)


def publish_loop(client):
    while True:
        time.sleep(PUBLISH_SEC)
        with lock:
            batch = list(pending)
            pending.clear()
        if not batch:
            continue
        values = {}
        for key in ("temperature", "humidity"):
            nums = [s[key] for s in batch if isinstance(s.get(key), (int, float))]
            if nums:
                values[key + "_avg"] = round(sum(nums) / len(nums), 2)
                values[key + "_max"] = max(nums)
        values["samples"] = len(batch)
        last = batch[-1]
        for key in ("fan", "light"):
            if key in last:
                values[key] = last[key]
        body = {CHILD_NAME: [{"ts": int(time.time() * 1000), "values": values}]}
        client.publish("v1/gateway/telemetry", json.dumps(body), qos=1)


# ------------------------------------------------------------------ local UI
app = Flask(__name__)

PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Home Gateway</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script></head>
<body style="font-family:sans-serif;max-width:720px;margin:1rem auto">
<h2>Smart Home Gateway</h2>
<p id="state">loading...</p>
<button onclick="ctl('fan',true)">Fan ON</button>
<button onclick="ctl('fan',false)">Fan OFF</button>
<button onclick="ctl('light',true)">Light ON</button>
<button onclick="ctl('light',false)">Light OFF</button>
<canvas id="c" height="120"></canvas>
<script>
const chart = new Chart(document.getElementById('c'), {type:'line',
  data:{labels:[],datasets:[{label:'Temperature',data:[]},{label:'Humidity',data:[]}]}});
async function refresh(){
  const s = await (await fetch('/api/state')).json();
  document.getElementById('state').textContent = JSON.stringify(s);
  const h = await (await fetch('/api/history')).json();
  chart.data.labels = h.map(x => new Date(x.ts).toLocaleTimeString());
  chart.data.datasets[0].data = h.map(x => x.temperature);
  chart.data.datasets[1].data = h.map(x => x.humidity);
  chart.update();
}
async function ctl(d,on){
  await fetch('/api/control',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({device:d,on:on})});
  refresh();
}
refresh(); setInterval(refresh, 5000);
</script></body></html>"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/api/state")
def api_state():
    with lock:
        return jsonify(latest)


@app.route("/api/history")
def api_history():
    with lock:
        return jsonify(list(history)[-120:])


@app.route("/api/control", methods=["POST"])
def api_control():
    body = request.get_json(force=True)
    device = body.get("device")
    if device not in ("fan", "light"):
        return jsonify({"error": "unknown device"}), 400
    try:
        return jsonify(hub_set(device, body.get("on")))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502


# ---------------------------------------------------------------------- main
def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smarthome-gateway")
    client.username_pw_set(GATEWAY_TOKEN)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(COREIOT_HOST, COREIOT_PORT, keepalive=60)
    client.loop_start()
    threading.Thread(target=poll_loop, daemon=True).start()
    threading.Thread(target=publish_loop, args=(client,), daemon=True).start()
    app.run(host="0.0.0.0", port=5000)


if __name__ == "__main__":
    main()
```

The RPC relay and the aggregation logic were unit-tested with stub modules in a sandbox. The script has **not** been run against a real CoreIOT server or the hub: expect to adjust field names and error handling during integration.

**Acceptance**

- The child device receives aggregated data every minute and shows the correct averages.
- A command sent from CoreIOT to the child device changes the real fan or light within about 3 s, and the RPC gets a reply.
- The local UI shows live values and its buttons control the devices.
- If the hub is unplugged, the UI shows `online: false` and the gateway recovers when the hub returns.

**Evidence:** screenshot of the child device telemetry in CoreIOT; clip of the RPC through the gateway; screenshots of the local UI; gateway log; `gateway.py` in the repository.

---

### 7.10 Optional extras (only after M3 is stable)

**T09 – AI on the gateway (1.0 pt).** On the gateway, compute simple features (mean, standard deviation, rate of change) over a sliding window of temperature and humidity. Train an anomaly detector (for example scikit-learn `IsolationForest`) on at least an hour of normal data. Every 30 s score the latest window; when an anomaly is detected publish `anomaly = true` and the score as telemetry of `smarthome-room-1`, and let a rule chain send a notification. Evidence: training script, normal vs anomalous data, the detection event reaching CoreIOT.

**T15 – CoreIOT gateway synchronised with the local gateway (2.0 pts).** The meaning of "synchronised" is not defined in the assignment. **Ask the lecturer first.** One reasonable reading: the gateway's configuration (poll interval, thresholds, device list) is stored as shared attributes of `smarthome-gateway` on CoreIOT and applied by the local gateway at start-up and on every change, while the local gateway reports its own status (online, hub reachable, last sync time) back as attributes. Do not start this before M4 is done.

**N07 – self-hosted ThingsBoard (1.0 bonus, fallback).** If the voice feature does not work well enough to claim N02, run ThingsBoard locally with Docker following the official installation guide, and move the demo (or a copy of the dashboard) to it. The course CoreIOT server stays mandatory for the main system.


### 7.11 Voice data and model pipeline (capture → transfer → train → export → deploy)

This section answers four questions: what is recorded, where the audio travels, where the model is trained, and how the trained model gets back to the hub. **Audio never goes through CoreIOT.** CoreIOT only receives the recognised command (`last_cmd`, `last_cmd_conf`) as ordinary telemetry.

#### 7.11.1 End-to-end data path

```
INMP441 ──I2S──► Hub (env:capture) ──USB serial, 921600 baud──► PC: collect.py ──► dataset/<label>/*.wav
                                                                                      │ upload (CLI or web)
                                                                                      ▼
                                   Training service (Edge Impulse Studio): label · MFCC · train · test
                                                                                      │ export "Arduino library" (.zip)
                                                                                      ▼
 firmware/hub/lib/smarthome_voice/ ──► Hub (env:hub): mic → inference → applyCommand → fan / light
                                                                      └──► MQTT: last_cmd, last_cmd_conf → CoreIOT
```

| Hop | From → To | Medium | Format | Tool | Size |
|---|---|---|---|---|---|
| 1 | INMP441 → hub | I2S wires | 32-bit slots with 24-bit data, 16 kHz | Capture firmware | – |
| 2 | Hub → PC | USB serial, 921600 baud | Framed 16-bit PCM (7.11.5), about 32 KB/s | `collect.py` | – |
| 3 | PC → disk | Files | 16 kHz mono 16-bit WAV, 1 s clips | `collect.py` | 32 KB per clip |
| 4 | PC → training service | HTTPS upload | WAV files; label read from the file name | Uploader CLI or web page | Tens of MB |
| 5 | Training service → PC | Download | Arduino library (zip) | Web page | Hundreds of KB to a few MB |
| 6 | PC → hub | USB flashing | Firmware containing the library | PlatformIO | – |
| 7 | Hub → CoreIOT | MQTT | `last_cmd`, `last_cmd_conf`, `model_version` | Hub firmware | A few bytes |

**Why USB serial for hop 2:** the board is already plugged in, there is no Wi-Fi setup and no packet loss. A TCP stream over Wi-Fi is the alternative if serial throughput gives trouble.

#### 7.11.2 Who does what

If one person holds both roles, every row is yours. The split shows which parts can be shared or handed over.

| Step | Hardware owner | Model owner |
|---|---|---|
| Wire the mic and check signal levels | ✔ | |
| Capture firmware and PC tool | ✔ | |
| Recording sessions | ✔ helps | ✔ organises (speakers, conditions) |
| Dataset curation, upload, training, evaluation | | ✔ |
| Export and delivery of the library with notes | | ✔ |
| Integration on the hub, threshold tuning, measurement on the board | ✔ | joint |
| Feeding mistakes back and retraining | ✔ reports them | ✔ retrains |

#### 7.11.3 One audio front-end for capture and inference

The model learns from the numbers the capture firmware produces, so inference must feed it **exactly the same conversion**. Keep it in one shared header, used by both firmwares.

`firmware/common/audio_frontend.h`

```cpp
#pragma once
#include <stdint.h>

#define AUDIO_SAMPLE_RATE 16000

// INMP441: 24-bit data left-justified in a 32-bit slot. Shifting right selects the gain:
// a larger shift = lower gain. Choose it with `collect.py --monitor`, then FREEZE it.
#ifndef AUDIO_GAIN_SHIFT
#define AUDIO_GAIN_SHIFT 14
#endif

static inline int16_t pcm16_from_i2s(int32_t raw) {
  int32_t s = raw >> AUDIO_GAIN_SHIFT;
  if (s > 32767)  s = 32767;
  if (s < -32768) s = -32768;
  return (int16_t)s;
}
```

Choosing the shift: with normal speech at about 1 m, the level meter should show peaks of roughly 3,000 to 20,000 and never 32767 (clipping). **Freeze the value before recording the dataset.** If it is changed later, everything recorded with the old value must be recorded again, otherwise training and inference no longer match and accuracy collapses.

#### 7.11.4 Capture firmware (hub, separate PlatformIO environment)

Add to `firmware/hub/platformio.ini`:

```ini
[env:hub]
; ... existing settings ...
build_src_filter = +<*> -<capture_main.cpp>

[env:capture]
extends = env:hub
build_src_filter = -<*> +<capture_main.cpp>
monitor_speed = 921600
```

`firmware/hub/src/capture_main.cpp`  (build and flash with `pio run -e capture -t upload`)

```cpp
#include <Arduino.h>
#include <driver/i2s.h>
#include "pins.h"
#include "audio_frontend.h"

static const int FRAME_SAMPLES = 256;          // 16 ms per frame at 16 kHz

static void i2sInit() {
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_RX);
  cfg.sample_rate = AUDIO_SAMPLE_RATE;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;          // L/R pin tied to GND
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  cfg.dma_buf_count = 8;
  cfg.dma_buf_len = FRAME_SAMPLES;
  i2s_driver_install(I2S_NUM_0, &cfg, 0, NULL);

  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = PIN_I2S_SCK;
  pins.ws_io_num = PIN_I2S_WS;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = PIN_I2S_SD;
  i2s_set_pin(I2S_NUM_0, &pins);
}

void setup() {
  Serial.begin(921600);        // no other prints in this firmware: they would corrupt the stream
  i2sInit();
}

void loop() {
  static int32_t raw[FRAME_SAMPLES];
  static int16_t pcm[FRAME_SAMPLES];
  static uint16_t seq = 0;

  size_t bytes = 0;
  i2s_read(I2S_NUM_0, raw, sizeof(raw), &bytes, portMAX_DELAY);
  const uint16_t n = bytes / sizeof(int32_t);
  for (uint16_t i = 0; i < n; i++) pcm[i] = pcm16_from_i2s(raw[i]);

  uint8_t hdr[6] = {0xAA, 0x55, (uint8_t)(seq & 0xFF), (uint8_t)(seq >> 8),
                    (uint8_t)(n & 0xFF), (uint8_t)(n >> 8)};
  uint8_t cs = 0;
  for (int i = 2; i < 6; i++) cs ^= hdr[i];                 // checksum covers seq, count, samples
  const uint8_t *p = (const uint8_t *)pcm;
  for (uint16_t i = 0; i < n * 2; i++) cs ^= p[i];

  Serial.write(hdr, sizeof(hdr));
  Serial.write(p, n * 2);
  Serial.write(cs);
  seq++;
}
```

This firmware has not been compiled or run on a board. Test it first with `collect.py --monitor` (section 7.11.6).

#### 7.11.5 Serial frame format (little-endian)

| Bytes | Field | Notes |
|---|---|---|
| 2 | Magic `0xAA 0x55` | Frame start; the PC re-synchronises on it |
| 2 | `seq` (uint16) | Increments per frame; gaps mean lost frames |
| 2 | `count` (uint16) | Number of samples (256) |
| 2 × count | Samples (int16) | Output of `pcm16_from_i2s()` |
| 1 | Checksum | XOR of every byte from `seq` to the last sample byte |

One frame is 519 bytes every 16 ms, about 32 KB/s, well inside 921600 baud (about 92 KB/s). If the board uses a native USB serial port, the baud setting is ignored and the stream still works.

#### 7.11.6 PC tools

Install: `pip install pyserial`. Put both files in `tools/audio/`. **Close the serial monitor first**: only one program can use the port.

Check the microphone and choose the gain shift:

```bash
python collect.py --port COM5 --monitor
```

There are two recording modes. Use the **long-take mode** for the bulk of the dataset: it is several times faster.

**Long-take mode** (recommended): you press Enter, then repeat the command about every 2 seconds for the length of the take. The tool detects each utterance and saves a 1 s clip centred on it.

```bash
# commands: say the phrase every ~2 s for 40 s, repeat takes until 200 clips are saved
python collect.py --port COM5 --speaker an --session s1 --auto 40 --count 200 --labels bat_den
python collect.py --port COM5 --speaker an --session s1 --auto 40 --count 200 --labels tat_den bat_quat tat_quat

# background and other speech: the take is chopped into consecutive 1 s clips
python collect.py --port COM5 --speaker an --session s1 --auto 60 --count 200 --labels noise unknown
```

For `noise`, make the real background (silence, fan running, relay clicks, keyboard, low music). For `unknown`, read other words and sentences aloud without stopping. A clip is accepted only if the whole utterance fits in the 1 s window and its edges are quiet, so leave about 1.5–2 s between words. If the tool reports "nothing detected", speak closer or louder, or lower `--threshold`.

**One-clip mode** (slower, very clean, good for the test session): one Enter press per clip.

```bash
python collect.py --port COM5 --speaker an --session s1 --count 30 --labels bat_den tat_den bat_quat tat_quat
```

In both modes the tool rejects a take if any frame was lost, warns on clipping or a very quiet signal, and saves `dataset/<label>/<label>.<speaker>.<session>.<nnn>.wav`.

`tools/audio/serial_frames.py`

```python
"""Parser for the PCM frames streamed by the hub capture firmware (guide section 7.11).

Frame layout (little-endian):
  0xAA 0x55 | seq (u16) | count (u16) | count x int16 samples | checksum (u8)
checksum = XOR of every byte from seq up to and including the last sample byte.
"""

MAGIC = b"\xAA\x55"
HEADER_LEN = 6            # magic (2) + seq (2) + count (2)
MAX_SAMPLES = 2048        # sanity limit used to reject false magic bytes


def checksum(data: bytes) -> int:
    c = 0
    for b in data:
        c ^= b
    return c


def parse_frames(buf: bytearray):
    """Remove every complete, valid frame from `buf`; return [(seq, pcm_bytes), ...].

    Corrupted or misaligned bytes are skipped, so the parser re-synchronises by itself.
    """
    frames = []
    while True:
        i = buf.find(MAGIC)
        if i < 0:
            del buf[:-1]              # keep the last byte: it may be the start of a magic pair
            break
        if i > 0:
            del buf[:i]
        if len(buf) < HEADER_LEN:
            break
        seq = buf[2] | (buf[3] << 8)
        n = buf[4] | (buf[5] << 8)
        if n == 0 or n > MAX_SAMPLES:  # implausible length: false magic
            del buf[:1]
            continue
        total = HEADER_LEN + 2 * n + 1
        if len(buf) < total:
            break
        if checksum(bytes(buf[2:total - 1])) != buf[total - 1]:
            del buf[:1]
            continue
        frames.append((seq, bytes(buf[HEADER_LEN:total - 1])))
        del buf[:total]
    return frames
```

`tools/audio/collect.py`

```python
#!/usr/bin/env python3
"""Voice dataset collection tool (guide section 7.11).

Reads the PCM stream sent by the hub capture firmware over USB serial and writes
labelled 16 kHz / mono / 16-bit WAV files:  dataset/<label>/<label>.<speaker>.<session>.<nnn>.wav

Examples
  python collect.py --port COM5 --monitor
  # one clip per Enter press (slow, very clean)
  python collect.py --port COM5 --speaker an --session s1 --count 30 --labels bat_den tat_den
  # long takes: repeat the word every ~2 s for 40 s; the tool cuts one 1 s clip per utterance
  python collect.py --port COM5 --speaker an --session s1 --auto 40 --count 100 --labels bat_den tat_den
  # background and other speech: the take is chopped into consecutive 1 s clips
  python collect.py --port COM5 --speaker an --session s1 --auto 60 --count 200 --labels noise unknown
"""
import argparse
import array
import glob
import os
import time
import wave

from serial_frames import parse_frames

SAMPLE_RATE = 16000
BAUD = 921600


class Recorder:
    """Pulls frames from a serial-like object (needs read, in_waiting, reset_input_buffer)."""

    def __init__(self, ser):
        self.ser = ser
        self.buf = bytearray()
        self.last_seq = None

    def _pump(self):
        data = self.ser.read(self.ser.in_waiting or 1)
        if data:
            self.buf.extend(data)
        return parse_frames(self.buf)

    def flush(self):
        self.ser.reset_input_buffer()
        self.buf.clear()
        self.last_seq = None

    def record(self, seconds):
        """Return (pcm_bytes, lost_frames) for the next `seconds` of audio."""
        need = int(seconds * SAMPLE_RATE) * 2
        pcm = bytearray()
        lost = 0
        while len(pcm) < need:
            for seq, payload in self._pump():
                if self.last_seq is not None:
                    lost += (seq - self.last_seq - 1) & 0xFFFF
                self.last_seq = seq
                pcm.extend(payload)
        return bytes(pcm[:need]), lost


def to_samples(pcm):
    s = array.array("h")
    s.frombytes(pcm)                      # little-endian host assumed (x86 / ARM PCs)
    return s


def level(pcm):
    s = to_samples(pcm)
    if not s:
        return 0, 0.0
    peak = max(abs(v) for v in s)
    rms = (sum(v * v for v in s) / len(s)) ** 0.5
    return peak, rms


def crop_peak(pcm, seconds=1.0):
    """Cut a window of `seconds` centred on the loudest 20 ms of the recording."""
    s = to_samples(pcm)
    n = int(seconds * SAMPLE_RATE)
    if len(s) <= n:
        return pcm
    chunk = SAMPLE_RATE // 50
    best, best_e = 0, -1
    for start in range(0, len(s) - chunk + 1, chunk):
        e = sum(v * v for v in s[start:start + chunk])
        if e > best_e:
            best, best_e = start, e
    begin = min(max(best + chunk // 2 - n // 2, 0), len(s) - n)
    return s[begin:begin + n].tobytes()


def crop_center(pcm, seconds=1.0):
    s = to_samples(pcm)
    n = int(seconds * SAMPLE_RATE)
    if len(s) <= n:
        return pcm
    begin = (len(s) - n) // 2
    return s[begin:begin + n].tobytes()


FRAME = SAMPLE_RATE // 50          # 20 ms


def frame_rms(s):
    out = []
    for start in range(0, len(s) - FRAME + 1, FRAME):
        seg = s[start:start + FRAME]
        out.append((sum(v * v for v in seg) / FRAME) ** 0.5)
    return out


def segment_utterances(pcm, seconds=1.0, threshold=0.0, min_len=0.08, max_len=0.95, hang=0.2):
    """Find isolated utterances in a long take; return 1 s clips centred on each one.

    An utterance is a run of loud 20 ms frames (RMS above `threshold`; 0 = automatic:
    4 x the quiet floor, at least 60). Skipped: clicks that are too short, utterances that are
    too long to fit in the window, events too close to the recording edges, and windows whose
    first or last 40 ms are loud (a word cut off, or a neighbour too close: leave 1.5-2 s
    between utterances). Words closer than 0.2 s merge into one event and are skipped as too long.
    """
    s = to_samples(pcm)
    n = int(seconds * SAMPLE_RATE)
    e = frame_rms(s)
    if not e:
        return []
    if threshold <= 0:
        floor = sorted(e)[len(e) // 5]            # 20th percentile = quiet floor
        threshold = max(4 * floor, 60.0)
    hang_frames = int(hang * 50)
    events = []
    start, last, quiet = None, 0, 0
    for i, v in enumerate(e):
        if v >= threshold:
            if start is None:
                start = i
            last, quiet = i, 0
        elif start is not None:
            quiet += 1
            if quiet > hang_frames:
                events.append((start, last + 1))
                start = None
    if start is not None:
        events.append((start, last + 1))

    clips = []
    for a, b in events:
        dur = (b - a) / 50
        if dur < min_len or dur > max_len:
            continue
        mid = ((a + b) // 2) * FRAME + FRAME // 2
        begin = mid - n // 2
        if begin < 0 or begin + n > len(s):
            continue
        win_a, win_b = begin // FRAME, (begin + n) // FRAME
        if any(v >= threshold for v in e[win_a:win_a + 2] + e[win_b - 2:win_b]):
            continue
        clips.append(s[begin:begin + n].tobytes())
    return clips


def chop(pcm, seconds=1.0):
    """Cut a take into consecutive clips (used for background noise and 'unknown' speech)."""
    n = int(seconds * SAMPLE_RATE) * 2
    return [pcm[i:i + n] for i in range(0, len(pcm) - n + 1, n)]


def save_wav(path, pcm):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)


def monitor(rec):
    """Live level meter: use it to check the microphone and to choose AUDIO_GAIN_SHIFT."""
    rec.flush()
    print("Level meter (Ctrl+C to stop). Speak normally: peaks should reach ~3000-20000, never 32767.")
    while True:
        pcm, lost = rec.record(0.25)
        peak, rms = level(pcm)
        bar = "#" * min(60, peak // 600)
        print(f"peak {peak:6d}  rms {rms:8.1f}  lost {lost:3d}  {bar}")


def collect(rec, args):
    for label in args.labels:
        folder = os.path.join(args.out, label)
        prefix = f"{label}.{args.speaker}.{args.session}."
        existing = len(glob.glob(os.path.join(folder, prefix + "*.wav")))
        for k in range(args.count):
            idx = existing + k + 1
            while True:
                input(f"[{label} {k + 1}/{args.count}] press Enter, then say / make it ... ")
                time.sleep(0.2)
                rec.flush()
                print("  recording ...")
                pcm, lost = rec.record(args.window)
                if label == "noise":
                    clip = crop_center(pcm, 1.0)
                else:
                    clip = crop_peak(pcm, 1.0)
                peak, rms = level(clip)
                if lost:
                    print(f"  {lost} frame(s) lost, recording discarded: try again")
                    continue
                if peak >= 32000:
                    print("  clipping: increase AUDIO_GAIN_SHIFT (lower gain) in audio_frontend.h")
                if peak < 300 and label != "noise":
                    print("  very quiet: speak closer or check the microphone")
                path = os.path.join(folder, f"{prefix}{idx:03d}.wav")
                save_wav(path, clip)
                print(f"  saved {path}  peak {peak}  rms {rms:.0f}")
                break


def collect_auto(rec, args):
    for label in args.labels:
        folder = os.path.join(args.out, label)
        prefix = f"{label}.{args.speaker}.{args.session}."
        idx = len(glob.glob(os.path.join(folder, prefix + "*.wav")))
        saved = 0
        while saved < args.count:
            if label in ("noise", "unknown"):
                msg = "make the background sound / read other words aloud, non-stop"
            else:
                msg = "say it every ~2 s"
            input(f"[{label} {saved}/{args.count}] press Enter, then {msg} for {args.auto:.0f} s ... ")
            time.sleep(0.2)
            rec.flush()
            print("  recording ...")
            pcm, lost = rec.record(args.auto)
            if lost:
                print(f"  {lost} frame(s) lost, take discarded: try again")
                continue
            if label in ("noise", "unknown"):
                clips = chop(pcm)
            else:
                clips = segment_utterances(pcm, threshold=args.threshold)
            for clip in clips:
                idx += 1
                save_wav(os.path.join(folder, f"{prefix}{idx:03d}.wav"), clip)
            saved += len(clips)
            peak, _ = level(pcm)
            print(f"  {len(clips)} clip(s) saved ({saved}/{args.count}), take peak {peak}")
            if peak >= 32000:
                print("  clipping: increase AUDIO_GAIN_SHIFT (lower gain) in audio_frontend.h")
            if label not in ("noise", "unknown") and not clips:
                print("  nothing detected: speak louder / closer, pause ~2 s between words, or lower --threshold")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", required=True, help="serial port, e.g. COM5 or /dev/ttyACM0")
    ap.add_argument("--monitor", action="store_true", help="show a live level meter and exit")
    ap.add_argument("--labels", nargs="+", default=["bat_den", "tat_den", "bat_quat", "tat_quat", "noise", "unknown"])
    ap.add_argument("--count", type=int, default=30, help="clips per label in this run")
    ap.add_argument("--speaker", default="spk1")
    ap.add_argument("--session", default="s1")
    ap.add_argument("--window", type=float, default=2.0, help="seconds recorded before cropping to 1 s")
    ap.add_argument("--auto", type=float, default=0.0,
                    help="long-take mode: seconds per take (e.g. 40); cuts clips automatically")
    ap.add_argument("--threshold", type=float, default=0.0,
                    help="auto mode: RMS threshold for an utterance (0 = automatic)")
    ap.add_argument("--out", default="dataset")
    args = ap.parse_args()

    import serial                         # pip install pyserial
    ser = serial.Serial(args.port, BAUD, timeout=0.1)
    rec = Recorder(ser)
    try:
        if args.monitor:
            monitor(rec)
        elif args.auto > 0:
            collect_auto(rec, args)
        else:
            collect(rec, args)
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        ser.close()


if __name__ == "__main__":
    main()
```

The frame parser, the recorder, the frame-loss counting, the peak cropping, the WAV writer and the long-take mode (utterance detection, rejection of clicks, over-long words, words too close to the edges, and merged words) were tested in a sandbox against simulated audio. The serial-port part was **not** tested with real hardware, and the detection threshold may need adjusting with your real voice and room.

#### 7.11.7 Dataset plan (what to record)

| Label | What to record | Pragmatic minimum | Target | Notes |
|---|---|---|---|---|
| `bat_den`, `tat_den`, `bat_quat`, `tat_quat` | The four commands | 300 clips each (about 5 min) | 600 each (about 10 min) | At least 3 speakers; distances 0.5 m, 1 m, 2–3 m; fan on and off; different speed and loudness |
| `noise` | Background sounds | 300 | 600 | Silence, the fan running, relay clicks, keyboard, music or TV at low volume |
| `unknown` | Other words and sentences | 300 | 600 | Other Vietnamese words (including similar-sounding ones), numbers, names, normal conversation |

Edge Impulse's keyword-spotting tutorial recommends **at least 10 minutes of data per class** and balanced classes. With 1 s clips that is about 600 clips per class, which is the "target" column. The "pragmatic minimum" gives a first working model faster; add data where the confusion matrix shows weakness. With 3 speakers, each records about 200 clips per command.

Rough recording time per speaker in long-take mode (saying a word every ~2 s, about 100 clips per 4–5 minutes): about 7–8 min per command (200 clips), about 30 min for the four commands, plus about 10 min for `noise` and 10 min for `unknown`: roughly one hour per speaker. These are estimates.

**Command words:** "bật" and "tắt" differ in the first syllable only and end with a similar short consonant, so `bat_*` and `tat_*` may be confused. If the confusion matrix shows this, consider more distinct words (for example "mở" versus "tắt") and rename the labels everywhere (contract, firmware, dashboard) at the same time.

Rules:

1. Keep the classes roughly balanced.
2. File name `label.speaker.session.nnn.wav`: the training tool reads the label from the part before the first dot.
3. Keep at least 20 % for **testing**, recorded in a **separate session** (another day or position), ideally with a speaker or conditions that are not in the training set. If the test clips come from the same sessions as training, the accuracy looks better than it really is.
4. Record in the real setting: the board where it will sit and the fan running.
5. Do **not** commit WAV files to Git (a 1 s clip is 32 KB, so 2,000 clips are about 64 MB). Keep them on a shared drive. Commit `dataset/README.md` with the counts per label, speaker and session, and the `AUDIO_GAIN_SHIFT` value used.

#### 7.11.8 Upload, train, evaluate, export (model owner)

This follows a hosted TinyML tool (Edge Impulse). Its web pages and command-line flags change over time, so follow the current official documentation for the exact steps.

1. Create a project. Install the command-line tools (`npm install -g edge-impulse-cli`) or upload through the web page.
2. Upload the clips. With the command-line tool, for each label folder: `edge-impulse-uploader --label bat_den --category training dataset/bat_den/*.wav`, and upload the separate test session with `--category testing` (the `split` category lets the tool divide the data automatically, but a separate test session gives an honest result). In the web page (Data acquisition, Upload existing data) the label can be read from the file name, which is the text before the first dot. Check the flags in the current CLI help.
3. Create the impulse: a time-series input with a 1000 ms window, an **Audio (MFCC)** block (the MFCC block is the one meant for human speech), and a **Neural Network (Keras)** classification block. The defaults are a reasonable first try.
4. Train. Typical starting values: about 100 epochs, learning rate about 0.005, noise and time-shift augmentation. Adjust after the first run.
5. Evaluate on the testing set and read the confusion matrix. Proposed acceptance: at least 90 % overall, and little confusion between `bat_*` and `tat_*`, and between commands and `noise` / `unknown`.
6. Check the size and speed estimates the tool shows for the target device. Proposed limits: the model plus the firmware fit inside one OTA app slot (section 5.4), and one inference takes well under about 200 ms on the ESP32-S3.
7. Export as an **Arduino library** (the quantized, optimised variant if accuracy stays acceptable). Name the zip `smarthome_voice_v<N>.zip`.
8. Deliver the zip with notes: version, label order, window length, recommended confidence threshold, RAM / flash / latency estimates, training and test accuracy.

Keep screenshots of each step: they are the evidence for T05.

**Alternative if the lecturer requires a self-built pipeline:** extract MFCC features in Python (for example with librosa), train a small CNN in TensorFlow / Keras, convert it with post-training int8 quantization, then run it with TensorFlow Lite Micro on the ESP32-S3 together with an MFCC front-end implemented on the device. It is much more work, so do it only if required.

#### 7.11.9 Deploy on the hub

1. Unzip the library into `firmware/hub/lib/smarthome_voice/` (PlatformIO builds libraries found in `lib/`).
2. Start from the continuous-microphone example inside the library and replace its microphone code with the I2S setup of test B3, converting every sample with `pcm16_from_i2s()`.
3. Run inference on sliding windows in its own task, and call `applyCommand(label, confidence)` on a result (section 7.7).
4. Print the model version at boot (for example `[KWS] model smarthome_voice v2`) and publish it as the client attribute `model_version`.
5. Check the RAM and flash figures after `pio run`, and that the firmware still fits the OTA slot.

#### 7.11.10 Iteration loop

1. Test on the board in the real setting (M-07, M-08). Log every failure: what was said, what was recognised, confidence, distance, fan on or off, noise.
2. Record more of exactly those cases with the capture kit (a new `session`), add them to the training set, retrain, and deliver version N+1.
3. Freeze the model at the start of week 4.

#### 7.11.11 Acceptance

- **Capture:** `--monitor` shows sensible levels; 10 recorded clips open in an audio editor (for example Audacity) as clean 16 kHz mono audio; no frames are lost.
- **Dataset:** counts per label and per speaker are documented; a separate test session exists.
- **Model:** test accuracy and the confusion matrix are recorded; the zip is delivered with the notes of 7.11.8.
- **Board:** M-07 to M-09 are measured with that exact version, and `model_version` is visible on the dashboard.

If the I2S microphone cannot be used at all, see the fallback in section 7.7.

#### 7.11.12 Runbook: do it in this order

| Step | What | Rough time (first-time estimate) |
|---|---|---|
| 1 | Wire the mic and pass bring-up test B3 | 30 min |
| 2 | Flash `env:capture`, run `collect.py --monitor`, choose `AUDIO_GAIN_SHIFT`, **freeze it** | 30–60 min |
| 3 | Record the training set: per speaker, the four commands, `noise` and `unknown` in long-take mode | About 1 h per speaker |
| 4 | Record the **test set** in a separate session (another day or position, one-clip mode) | 30 min |
| 5 | Edge Impulse: create the project, upload, create the impulse, train | 1–2 h the first time |
| 6 | Read the confusion matrix, record more data for weak classes, retrain | 1–3 h |
| 7 | Export the library, integrate it on the hub, test on the board | 2–4 h |
| 8 | Measure M-07 to M-09, log failures, iterate until the freeze | 2–4 h |

All figures are rough estimates for someone doing this for the first time. Steps 3 and 4 are the part that needs other people's voices, so schedule them early.

---

## 8. Test and measurement plan (report section 4)

Targets are **[PROPOSED]**: adjust them after the first measurements, but always report the real numbers.

| ID | Feature | Procedure | Metric | Target |
|---|---|---|---|---|
| M-01 | DHT20 accuracy | Compare with a reference thermometer / hygrometer at 3 conditions, 10 readings each | Mean error | ±1 °C, ±5 %RH |
| M-02 | ESP-NOW loss vs distance | 200 packets at 1, 3, 5, 10 m line-of-sight and once through a wall; loss from `seq` gaps | Loss % | < 5 % up to 5 m |
| M-03 | ESP-NOW channel recovery | Change the router channel (or use a phone hotspot), restart the node | Time until data resumes | < 60 s |
| M-04 | Sensor → dashboard latency | Compare node send time with CoreIOT timestamp | Seconds | < 15 s |
| M-05 | Dashboard → actuator latency | Press a switch, measure until the relay / fan responds (video frames or serial timestamps) | Seconds | < 2 s |
| M-06 | Auto-fan rule | From a reading above the threshold to the fan starting; also fan-off with hysteresis | Seconds | < 15 s |
| M-07 | Voice accuracy on the board | 4 commands × 20 trials × 3 conditions (1 m quiet, 3 m quiet, 1 m with the fan on) | Success rate | ≥ 90 % at 1 m quiet |
| M-08 | Voice false triggers | 10 min of TV or conversation without commands | Count | ≤ 1 |
| M-09 | Voice latency | End of the utterance to the actuator | Seconds | < 1.5 s |
| M-10 | Local web | Offline test; response time of `/api/status` | Pass / ms | Pass, < 200 ms |
| M-11 | OTA | 3 runs of 1.0.0 → 1.1.0 → 1.2.0 | Success, duration | 3/3 |
| M-12 | Stability soak | 2 h with periodic toggles | Unexplained resets, MQTT drops | 0 resets |
| M-13 | Power | Relay switching while Wi-Fi is active, 20 cycles | Resets | 0 |
| M-14 | Gateway | Aggregated values vs hub values; RPC via gateway | Match, seconds | Match, < 3 s |

Results table (copy into the report)

| ID | Date | Setup | Result | Pass? | Evidence file |
|---|---|---|---|---|---|
| | | | | | |

---

## 9. Evidence checklist and demo video script

### 9.1 Evidence per factor

| Factor | Evidence to save in `docs/evidence/` |
|---|---|
| T11 | Dashboard screenshots (normal, alarm); switch-control clip; dashboard JSON |
| T12 | Rule chain screenshot and JSON; clip temperature ↑ → fan on; alarm list |
| T13 | Notification screenshot with time; matching alarm |
| T07 | Phone screenshots and clip; offline proof; `/api/status` response |
| T06 | Serial logs of node and hub; unplug clip; loss table |
| T04 / N02 | Clip (video + sound) of the four commands; serial `[KWS]` logs; accuracy and latency tables |
| T05 | Dataset statistics, training log, accuracy / confusion matrix, exported model (from the model owner) |
| T14 | OTA package screenshot, status transitions, serial log, before / after clip |
| T08 / T10 | Child device screenshot, RPC-via-gateway clip, UI screenshots, gateway log |
| All | Photo of the assembled hardware, wiring diagram, repository link |

### 9.2 Demo video script (target ≤ 10 min)

| Scene | Content | Factors | Time |
|---|---|---|---|
| 1 | Idea, architecture diagram, hardware tour | – | 1:00 |
| 2 | Live dashboard values and charts | T11 | 0:45 |
| 3 | Switch fan and light from the dashboard | T11 | 0:45 |
| 4 | Warm the sensor: auto fan, alarm, notification | T12, T13 | 1:30 |
| 5 | Local web page, with Internet disconnected | T07 | 0:45 |
| 6 | Unplug and replug the node; change channel | T06 | 1:00 |
| 7 | Dataset, training and exported model (model owner) | T05 | 0:45 |
| 8 | Voice commands, including with the fan running | T04, N02 | 1:30 |
| 9 | OTA from 1.0.0 to 1.1.0 | T14 | 1:15 |
| 10 | Gateway UI, child device, command through the gateway | T08, T10 | 1:00 |

Record each scene separately, show the real device and the screen in the same shot, and cut to the time limit.

---

## 10. Report and GitHub deliverables

### 10.1 Report structure (from the assignment)

| Section | Content to take from this guide |
|---|---|
| 1. Introduction | Concept (1.1), features F1–F7 (2.4), at least 5 references (Appendix C is a starting point) |
| 2. System analysis | Functional decomposition, layers (Sensor, Gateway, AI, Communication, Cloud), mapping table (2.1, 2.4), architecture (3.1) |
| 3. Implementation | Sections 4–7 and what was inherited vs added |
| 4. Measurements | Section 8 tables with real numbers |
| 5. Conclusion | Results, limits (for example ESP-NOW channel dependence, 3.3 V relay load), future work |
| 6. Source-code guide | The repository `README.md` |

**Mandatory tables:** the **technology self-assessment table** and the **work allocation table**.

| Code | Feature | Done? | Completion % | Evidence link |
|---|---|---|---|---|
| T11 | | | | |

| Member | Student ID | Tasks | Factors | Approx. effort % |
|---|---|---|---|---|
| | | | | |

State the **scope of AI-tool use** (which parts were AI-assisted) and **what was inherited** from sample projects or libraries. Every member must be able to explain their own part during the oral exam, so each member should commit their own work.

### 10.2 `README.md` must contain

Prerequisites, wiring diagram and pin table, how to configure `secrets.h` and `.env`, build and flash steps for the hub and node, how to import the dashboard and rule chain JSON, how to run the gateway, how to run each test, known limitations.

---

## 11. Schedule, responsibilities, risks

### 11.1 Five-week plan **[PROPOSED]**

Assumes about five weeks remain before the week-16 deadline: map the weeks to your calendar.

| Week | Hardware / firmware | CoreIOT / gateway | Model-owner interface | Gate |
|---|---|---|---|---|
| 1 | Environment, bring-up tests B1–B5, repository, hub online (telemetry and RPC), mock voice command | Devices and tokens, dashboard skeleton | Contract (7.7), capture kit (7.11) | Section 4.5 table complete |
| 2 | Web server (T07), ESP-NOW node and receiver (T06) | Dashboard, rule chain, notification (T11–T13) | Joint data recording; model v1 at the end of the week | **M1: 3.5** |
| 3 | Integrate model v1 on the hub, tune thresholds, send mistakes back | Dashboard polish, export JSON | Model v2 | **M2: 7.0** (+ N02) |
| 4 | OTA (T14), long-run stability | Start the gateway (T08, T10) | Model frozen | **M3: 9.0** |
| 5 | Finish gateway, **feature freeze early in the week**; measurements, video, report, README | | Evidence for T05 | **M4: 11.0** |

If M3 slips, drop the gateway work and keep the time for the report. If voice quality is poor at the end of week 3, use the fallbacks in section 7.7 and 7.10 (N07).

### 11.2 Responsibilities (fill in)

| Area | Owner | Notes |
|---|---|---|
| Hardware, hub and node firmware, web server, OTA | (you) | |
| Voice model (data, recording, training, export) | (you, per the role update in section 0) | Teammates or friends lend their voices; procedure in 7.11 |
| CoreIOT dashboard, rule chain, notification, gateway | (to assign) | If the team has two people, split it between both |
| Report, README, video | Shared | |

### 11.3 Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| Microphone gives no usable audio (wiring, gain, defective unit) | Lose T04, T05, N02 | Test B3 early, then `collect.py --monitor`; buy a spare INMP441; phone fallback (7.7) |
| ESP-NOW channel mismatch | Node data lost | Channel scan and stored channel (7.6); fixed-channel hotspot for demos |
| Relay load resets the board | Random reboots | 5 V relay module or USB switch, separate fan supply (4.4) |
| Wrong partition table / firmware too large | OTA fails | Check flash size first (5.4); size report after each build |
| CoreIOT permissions or version differences | Missing node types or menus | Test rule chain and notification options early; ask the lecturer |
| SDK API changes between versions | Code does not compile | Pin versions, use the examples shipped with the pinned version |
| TLS or voice model exhausts RAM | Crashes | Plain MQTT unless required; measure heap; pause audio during OTA |
| Late integration | Last-week panic | Mock voice path, feature freeze in week 5 |
| Light module is not addressable | Light not controllable as planned | Test B5 in week 1; fall back to a plain GPIO or a relay |
| Capture and inference use different audio conversion | Accuracy collapses | One shared `audio_frontend.h`; never change the shift after data collection starts |

---

## 12. Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| Upload fails to connect | Not in download mode, or charge-only cable | Hold BOOT, press RST, retry; use a data cable |
| No COM port | Missing USB driver | Install the driver for the board's USB chip **[VERIFY]** |
| DHT20 not found | Wiring, wrong pins, no pull-ups | Run B2; check SDA = 11 and SCL = 12; add 4.7 k–10 k pull-ups |
| Mic reads 0 or a constant | Wrong pins, VDD, or L/R | Run B3; check SCK 7, WS 8, SD 9, VDD 3.3 V, L/R to GND |
| Fan reacts on LOW | Active-low module | Set `FAN_ACTIVE` to `LOW` |
| Board resets when the relay closes | 3.3 V overload | Use 5 V relay or USB switch; power the fan separately |
| MQTT does not connect | Wrong host, port or token | Re-check with `mosquitto_pub` (6.3) |
| Widget stays empty | Key name typo | Compare with the data model (6.4) |
| RPC never arrives | Not subscribed to `v1/devices/me/rpc/request/+` | Check the subscription and the reply topic |
| Rule never fires | Attribute missing or wrong metadata key | Turn on node debug and read the metadata |
| ESP-NOW node sends but the hub hears nothing | Different Wi-Fi channel | Read `WiFi.channel()` on the hub; let the node rescan |
| OTA does not start | No OTA partitions, or firmware too large | Check the partition table and the size report |
| `smarthome-hub.local` does not resolve | mDNS unsupported on the PC | Use the hub's IP (DHCP reservation) |
| Gateway cannot reach CoreIOT | Wrong token or host | Test with `mosquitto_pub` using the gateway token |
| `collect.py` cannot open the port | Serial monitor still open, or wrong port name | Close every program using the port; check the port name |
| Capture shows no frames or garbage | Wrong firmware or baud rate | Flash `env:capture`; the tool uses 921600 baud |
| "frame(s) lost" messages | Bad cable or USB hub, busy PC | Use a direct port and a good cable; close heavy programs |
| Recordings clip or are very quiet | Wrong `AUDIO_GAIN_SHIFT` | Use `--monitor`, adjust the shift, reflash, and re-record everything made with the old value |

---

## Appendix A – MQTT / API quick reference

**Device API (ThingsBoard-style, username = access token, no password)**

| Purpose | Topic |
|---|---|
| Publish telemetry | `v1/devices/me/telemetry` |
| Publish client attributes | `v1/devices/me/attributes` |
| Receive shared attribute updates | subscribe `v1/devices/me/attributes` |
| Request attributes | publish `v1/devices/me/attributes/request/<id>`, reply on `v1/devices/me/attributes/response/+` |
| Receive RPC | subscribe `v1/devices/me/rpc/request/+` |
| Reply to RPC | publish `v1/devices/me/rpc/response/<id>` |

**OTA over MQTT (handled by the SDK; listed for debugging):** the device receives `fw_title`, `fw_version`, size and checksum as shared attributes, requests chunks on `v2/fw/request/<requestId>/chunk/<index>`, reads them on `v2/fw/response/...`, and reports OTA state and the current firmware version.

**Gateway API**

| Purpose | Topic and payload |
|---|---|
| Connect a child device | `v1/gateway/connect` ← `{"device":"smarthome-room-1"}` |
| Child telemetry | `v1/gateway/telemetry` ← `{"smarthome-room-1":[{"ts":1700000000000,"values":{"temperature_avg":25.1}}]}` |
| Child attributes | `v1/gateway/attributes` ← `{"smarthome-room-1":{"key":"value"}}` |
| RPC from CoreIOT | subscribe `v1/gateway/rpc` → `{"device":"smarthome-room-1","data":{"id":7,"method":"setFan","params":true}}` |
| RPC reply | publish `v1/gateway/rpc` ← `{"device":"smarthome-room-1","id":7,"data":{"success":true}}` |

**Hub REST API (section 7.5):** `GET /api/status`, `POST /api/fan`, `POST /api/light`, `GET /api/info`.

## Appendix B – Open items to verify

| # | Item | Why it matters |
|---|---|---|
| 1 | CoreIOT MQTT host, port, ThingsBoard version, permissions (rule chains, notifications, OTA, gateways) | Almost every cloud factor |
| 2 | YoloUNO flash size, PSRAM, USB mode and driver | Partition table, OTA, serial setup |
| 3 | Microphone model: **resolved**, it is an INMP441 | Nothing left to check |
| 4 | Light module type (addressable?) and its signal pin | Light control, resistors, relay need |
| 5 | Fan interface, voltage, control pin and active level | Fan control |
| 6 | Mini relay: printed supply voltage, terminals, trigger level | Relay wiring |
| 7 | Whether the four red I2C Grove ports share one bus | DHT20 placement |
| 8 | Lecturer: one voice feature mapped to T04, T05 and N02 | Scoring |
| 9 | Lecturer: a hosted training tool satisfies T05 | Scoring |
| 10 | Lecturer: hub both direct and via gateway satisfies T08 | Scoring |
| 11 | Lecturer: meaning of T15 "synchronised" | Optional factor |
| 12 | Which CoreIOT template or sample project is inherited for T11 | Report (inherited vs new) |

## Appendix C – Starter references

Verify each link and add the ones you actually use to the report (at least 5 references are required).

1. ThingsBoard documentation, MQTT Device API: https://thingsboard.io/docs/reference/mqtt-api/
2. ThingsBoard documentation, Gateway MQTT API: https://thingsboard.io/docs/reference/gateway-mqtt-api/
3. ThingsBoard documentation, OTA updates: https://thingsboard.io/docs/user-guide/ota-updates/
4. ThingsBoard Client SDK for Arduino: https://github.com/thingsboard/thingsboard-client-sdk
5. Espressif, ESP-NOW (ESP32-S3) API reference: https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/network/esp_now.html
6. YoloUNO official pinout image (provided by the course / board vendor)
7. Datasheets: ESP32-S3-WROOM-1, INMP441, DHT20
8. Documentation of the TinyML tool used by the model owner


## Appendix D – Requirement coverage and implementation status

This appendix answers two questions honestly: does this guide cover every requirement of the assignment, and how much of it is already code that you can use.

### D.1 Assignment requirements → where this guide covers them

| Requirement of the assignment | Where | Status |
|---|---|---|
| CoreIOT and ESP32-S3 YoloUNO as the platform | 1.2, 3, 4, 6 | Covered |
| Self-proposed topic, features described in the Introduction | 1.1, 2.4 | Covered (the report text still has to be written) |
| Several devices working together | 3 | Covered |
| Direct model, gateway model, or both | 3.1, 7.9 | Covered |
| Map every feature to T01–T15 / N01–N07 | 2.1, 2.4 | Covered |
| ΣT reaches 8 with a safety margin | 2.2 | Covered as a plan; T11–T14 depend on whoever does the CoreIOT side |
| Evidence for every counted factor | 9.1 | Covered (checklist) |
| Each selected factor has a specification and acceptance criteria | 7.2 – 7.11 | Covered |
| Report in PDF with the self-assessment and work-allocation tables | 10.1 | Outline and table templates only. The report is not written, and the lecturer's sample report file was not available to compare the section layout |
| GitHub repository, `README.md`, commit history | 5.2, 10.2 | Structure and checklist only. The README is not written |
| Demo video (5–10 min) of every registered feature | 9.2 | Script only |
| Citations, inherited parts, scope of AI use | 10.1, Appendix C | Checklist only |
| Optional proposal presentation (weeks 12–13) | – | Not covered. Reuse the content of sections 1.1, 2 and 3.1 |
| Deadlines and late penalty | 1.2, 11 | Covered |

### D.2 Implementation status of each part

| Part | Specification | Code in this guide | Tested |
|---|---|---|---|
| Bring-up tests B1–B5 | Yes | Full sketches | Not compiled, not run on a board |
| Hub: actuators, ESP-NOW receiver, web server | Yes | C++ skeletons | Not compiled |
| ESP-NOW node | Yes | C++ skeleton | Not compiled |
| **Hub: CoreIOT client (telemetry, attributes, RPC)** | Yes (data contract 6.4) | **None.** Follow the examples of the ThingsBoard SDK version you pin | – |
| **Hub: OTA client** | Yes (7.8) | **None.** Follow the SDK's OTA example | – |
| **Hub: `main.cpp` that ties all modules together** | Architecture only (7.1) | **None** | – |
| Voice: capture firmware | Yes | Full C++ | Not compiled, not run on a board |
| Voice: PC tools (`collect.py`, `serial_frames.py`) | Yes | Full Python | Simulated audio only; not with a real serial port |
| Voice: training and export | Procedure (7.11.8) | Not applicable | Not run |
| Voice: inference on the hub | Interface and steps (7.7, 7.11.9) | Outline only (depends on the exported library) | – |
| PC gateway and local UI | Yes | Full Python | Logic tested with stub modules; not against real CoreIOT or the hub |
| CoreIOT dashboard, rule chain, notification, OTA package | Yes | Not applicable (configured in the web UI) | Not verified on your CoreIOT account |

### D.3 What to do about the gaps

1. For the three bold rows (CoreIOT client, OTA client, `main.cpp`), follow the specification in 6.4, 7.1 and 7.8 and start from the examples shipped with the SDK version you pin. Ask for these to be written if you want them as code.
2. Treat every C++ snippet as a starting point: compile it, fix it, and note the result in the bring-up table.
3. Resolve the open items of Appendix B early, especially CoreIOT access, which decides whether T11–T14 are possible at all.
4. Write the report, the README and the video from the evidence you collect while building (section 9), not at the end.

*End of document.*
