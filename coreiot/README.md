# CoreIOT setup (T11, T12, T13, T14, gateway)

CoreIOT follows the ThingsBoard model. Menu names below are ThingsBoard PE/CE 3.x names. **[VERIFY]** marks anything that must be checked on the real account (version, permissions, node names). Take a screenshot of each finished step into `docs/evidence/`.

Key names are a contract with the firmware (`firmware/hub/src/cloud.cpp`, `state.cpp`). Do not rename them.

## 1. Devices and profile

1. **Entities > Device profiles > Add**: name `smarthome-hub-profile`. Transport: MQTT (default). Leave rule chain = root for now (set in section 3). **[VERIFY]** you may create profiles.
2. **Entities > Devices > Add** `smarthome-hub`, profile `smarthome-hub-profile`. Open it > **Copy access token**.
3. **Add** `smarthome-gateway`, tick **Is gateway**, copy its access token.
4. Device details > **Check connectivity**: note MQTT host and port (-> `secrets.h` and `gateway/.env`). **[VERIFY]** port 1883 plain vs TLS.
5. Test: `HUB_TOKEN=<token> COREIOT_HOST=<host> python tools/mqtt/fake_hub.py --once`, see values under **Latest telemetry**.
6. After the real hub boots, check **Attributes > Client**: `fw_version`, `model_version`, `ip`, `mac`.
7. **Attributes > Shared > Add** (hub): `tempThreshold` = 30 (double), `tempHysteresis` = 2 (double), `autoFan` = true (boolean), `kwsThreshold` = 0.65 (double). The hub reads them at connect and on change.

Telemetry keys sent every 10 s: `temperature, humidity, node_online, pkt_loss_pct, light, fan, last_cmd, last_cmd_conf, last_cmd_src, wifi_rssi, uptime_s`. RPC: `setFan`, `setLight` (param true/false), `getFan`, `getLight`.

## 2. Dashboard `Smart Home` (T11)

**Dashboards > Add** `Smart Home`, add alias `hub` = Single entity `smarthome-hub`. Widgets (Add widget > bundle in parentheses is the usual one, **[VERIFY]** names):

| Widget | Setting |
|---|---|
| Value card x2 (Cards) | `temperature` (unit C), `humidity` (%) |
| Timeseries line chart (Charts) | `temperature`, `humidity`, window 1 h; also 24 h |
| Switch / Slide toggle (Control widgets > RPC) x2 | Fan: get method `getFan`, set method `setFan`, value type boolean. Light: `getLight` / `setLight`. RPC request type "two-way" so the hub reply updates the switch |
| Status cards / LED indicators | `node_online`, `fan`, `light`, `wifi_rssi` |
| Entities table or text card | `last_cmd`, `last_cmd_conf`, `last_cmd_src`, attribute `fw_version` |
| Update shared attribute (Input widgets) x2 | `tempThreshold` (double), `autoFan` (boolean) |
| Alarms table (Alarm widgets) | alias `hub`, shows `HighTemperature` |

Optional second dashboard (or state) for the gateway child device `smarthome-room-1`: keys are `temperature_avg`, `temperature_max`, `humidity_avg`, `humidity_max`, `samples`, `fan`, `light`; switches use the same RPC method names.

Template note: record which CoreIOT template/sample you started from and what you added (report 3.x). **[VERIFY with lecturer]**

Acceptance: values refresh within ~10 s; a switch moves the real fan/light and keeps state after reload; changing `tempThreshold` changes T12 behaviour without reflashing. **Export** the dashboard JSON to `coreiot/dashboard_smart_home.json`.

## 3. Rule chain `SmartHome-Rules` (T12, auto fan with hysteresis)

**Rule chains > Add** `SmartHome-Rules`, then build (debug mode on while testing, off after):

```
Input -> Message Type Switch
  Post telemetry -> Originator attributes  (Shared attributes: tempThreshold, tempHysteresis, autoFan)
      -> Script filter "hot"  : msg.temperature !== undefined && msg.temperature > Number(metadata.shared_tempThreshold) && metadata.shared_autoFan === 'true'
          -> Create alarm  type HighTemperature, severity MAJOR      (clear-condition not set)
              Created -> Script transform -> RPC call request  {"method":"setFan","params":true}
              Created -> (notification, section 4)
      -> Script filter "cool" : msg.temperature !== undefined && msg.temperature < Number(metadata.shared_tempThreshold) - Number(metadata.shared_tempHysteresis)
          -> Clear alarm  type HighTemperature
              Cleared -> Script transform -> RPC call request {"method":"setFan","params":false}
```

Notes:
- The transform node sets `msg = {method:"setFan", params:true}` (metadata unchanged), then **RPC call request** (originator must be the hub, which it is). **[VERIFY]** you may need `metadata.oneway = 'true'` or a "Rpc call request" node variant; check the hub serial for `[RPC] id=... method=setFan params=1`.
- **[VERIFY]** metadata prefix for shared attributes (`shared_tempThreshold`) and whether values are strings; check in debug output and adjust the script.
- The alarm is created once per episode, so the fan command is sent once; a manual "fan off" is not overridden until the alarm clears.
- Attach: device profile `smarthome-hub-profile` > **Default rule chain** = `SmartHome-Rules` (or link from Root with a Rule chain node). **[VERIFY]** permission; otherwise ask the lecturer. Make sure the chain still forwards telemetry to **Save timeseries** (add it after Message Type Switch > Post telemetry, or the dashboard will be empty).
- Export JSON to `coreiot/rule_chain_smarthome.json`.

Acceptance: warm the sensor above threshold -> fan on within seconds and an alarm; cool below threshold - hysteresis -> fan off, alarm cleared; `autoFan` = false -> nothing happens (measure M-06).

## 4. Notification on high temperature (T13)

Option A (preferred, **[VERIFY]** Notification center exists): **Notification center > Recipients > Add** (your user), **Templates > Add** (type Alarm, text `High temperature: ${alarmOriginatorName} ${alarmSeverity}`), **Rules > Add**: trigger "Alarm", alarm type `HighTemperature`, notify on **created**, delivery Web (+ Email if configured), recipients as above.

Option B: in the rule chain, after "Alarm Created" add a `Send email` or REST API call node (e.g. a Telegram bot). Keep bot tokens out of Git.

Acceptance: one notification per episode, time matching the alarm on the dashboard.

## 5. OTA (T14)

1. **OTA updates > Add package**: title `smarthome-hub` (must equal `FW_TITLE`), version `1.1.0`, type Firmware, upload `firmware/hub/.pio/build/hub/firmware.bin` built with `FW_VERSION "1.1.0"` (see root `README.md`). Checksum: default; the hub verifies MD5 or SHA256, anything else is not verified.
2. Assign: device `smarthome-hub` > Firmware (or the device profile > OTA > Assigned firmware). **[VERIFY]**
3. Hub serial shows `[OTA] new firmware 1.1.0`, progress lines, then reboot. Telemetry `fw_state` goes DOWNLOADING -> UPDATED (or FAILED + `fw_error`); after reboot `current_fw_title` / `current_fw_version` and `fw_version` match.
4. Repeat with 1.2.0 (M-11: 3 runs). The first flash must have the two-slot partition table (`default_8MB.csv`). USB flashing stays as recovery.

## 6. Gateway

`smarthome-gateway` token goes in `gateway/.env` (`GATEWAY_TOKEN`). Run `python gateway.py`; after ~60 s child device `smarthome-room-1` appears (created via `v1/gateway/connect`). Add a switch widget bound to it (`setFan`/`getFan`) and check M-14. The hub then appears twice in CoreIOT (direct and via gateway) on purpose. **[VERIFY with lecturer]** that this counts for T08.
