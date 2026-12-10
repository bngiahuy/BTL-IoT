# Measurement results (guide section 8)

Raw files are in this folder. A row is only filled when the number comes from a file here.

| ID | Date | Setup | Result | Pass? | Evidence file |
|---|---|---|---|---|---|
| M-04 | 2026-11-27 | Light toggled by RPC, time until the new value is visible in CoreIOT telemetry, 10 samples | mean 5.68 s | Yes (< 15 s) | `cloud_20261127.csv` (`telemetry_visible_ms`) |
| M-05 | 2026-11-27 | Same run, RPC round trip from CoreIOT to the hub and back, 10 samples | mean 0.68 s | Yes (< 2 s) | `cloud_20261127.csv` (`rpc_roundtrip_ms`) |
| M-10 | 2026-11-27 | `GET /api/status` and `POST /api/light` on the hub, 30 samples each | status mean 36 ms (14 to 56), light mean 41 ms (20 to 67) | Yes (< 200 ms) | `local_20261127_211802.csv` |
| M-14 | 2026-11-27 | Gateway `POST /api/control` that forwards to the hub, 30 samples | mean 88 ms (max 122) | Yes (< 3 s) | `local_20261127_211802.csv` |
| M-11 | 2026-12-11 | OTA runs through CoreIOT, `fw_state` history | 3 successful runs, 31 to 32 s each (mean 31.3 s); 1.0.0 to 1.1.0 on 24/11 took 83 s (numbers only) | Yes, with notes (one failed attempt to the 1.1.0 package) | `../T14/ota_runs.md` |
| M-13 | 2026-12-11 | 20 on/off cycles of the fan (40 commands, 2 s per state) while Wi-Fi and MQTT are active; the project has a fan module, not a relay | 40 of 40 commands answered, state after each command matched, 0 resets, 0 failed requests | Yes (0 resets) | `m13_cycles_20261211_222650.csv`, `.txt` |

Notes:
- M-04, M-05, M-10 and M-14 are from 2026-11-27, firmware before 1.2.0. If time allows, repeat them on 1.2.0.
- M-14 above measures the gateway command path only. The comparison of aggregated values with the hub values is shown by `../T08/2026-12-11_child_device_telemetry.png`: `samples 12`, `temperature_avg 25.22`; the hub was reading about 25.2 to 25.4 degC at that time.
- At the start of the M-13 run the hub uptime was 286 s: the hub had been unplugged and powered again shortly before (cables were moved for the photos), not a reset caused by the test.

Voice and model (added 2026-12-12):

| ID | Result | File |
|---|---|---|
| M-07 | hub mic 27/32 (84 %), laptop mic 15/20 (75 %), phone mic 33/40 model-correct (82.5 %; runs 15/20 and 18/20), 21/40 accepted by hub (hub mic was near the speaker and took the command first; see `phone_mic_report_20261212.md`) | `voice_test_20261212_151329.*`, `phone_mic_20261212_152939.*`, `phone_mic_20261212_182650.*`, `phone_mic_20261212_183114.*` |
| M-08 | 3 false triggers in 20 s of normal talking (10 min TV test not done) | `voice_test_20261212_151329.txt` |
| M-09 | inference time per window 58 to 67 ms, mean 62.5 ms (58 values from `[KWS] window ... (NN ms)`); end-to-end delay not measured, design estimate 0.3 to 0.6 s | `kws_debug_20261212_011059.log`, `kws_debug_20261212_150245.log` |

Not measured yet: M-01 (needs a reference thermometer), M-02 (loss against distance; 0 % seen at short distance), M-03 (channel recovery), M-06 (auto-fan delay; 24/11 on and off values exist), M-12 (2 h soak).
