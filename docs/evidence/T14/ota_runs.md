# OTA runs (T14 / M-11)

Device `smarthome-hub`, profile `smarthome-hub-profile`, package title `smarthome-hub`. Times come from the CoreIOT `fw_state` telemetry history, 2026-12-11. Each successful run goes QUEUED -> INITIATED -> DOWNLOADING -> DOWNLOADED -> VERIFIED -> UPDATING -> UPDATED.

## Summary

| Run | Date | From -> To | LED | QUEUED | UPDATED | Total | Download (DOWNLOADING -> DOWNLOADED) | Evidence |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-11-24 | 1.0.0 -> 1.1.0 | green -> blue | 15:09:43 | 15:11:06 | 83 s | n/a | numbers only (`docs/report_draft.md`); no screenshot or clip in the repo |
| 2 | 2026-12-11 | 1.1.0 -> 1.2.0 | blue -> purple | 18:05:35 | 18:06:06 | 31 s | 28 s | `3_`..`6_*.png`, clip |
| 3 | 2026-12-11 | 1.2.0 -> 1.3.0 | purple -> cyan | 19:17:06 | 19:17:38 | 32 s | 29 s | `7_*.png`, clip |
| 4 | 2026-12-11 | 1.3.0 -> 1.2.0 | cyan -> purple | 19:18:43 | 19:19:14 | 31 s | 28 s | `7_*.png`, clip |

Runs 2 to 4 (same conditions, 845360-byte images): mean 31.3 s, min 31 s, max 32 s (n = 3). Run 1 (83 s) was measured with a different procedure and is not averaged with them.

After run 4 the hub reports `fw_version = 1.2.0` (hub `/api/status` at 19:20:39, `uptime_s` 88) and CoreIOT shows `current_fw_version = 1.2.0`, `fw_state = UPDATED` at 19:19:14. The checksum in the shared attributes matches the local file (`fw_checksum` of 1.2.0 = `c56c219c...455c97`).

## Run 2 detail (1.1.0 -> 1.2.0)

| Time | `fw_state` |
|---|---|
| 18:05:35 | QUEUED, INITIATED, DOWNLOADING |
| 18:06:03 | DOWNLOADED, VERIFIED, UPDATING |
| 18:06:06 | UPDATED |

## Failed attempt (documented, not counted)

- `fw_state` history shows QUEUED, INITIATED, DOWNLOADING at **19:11:52** and then **FAILED at 19:12:32**, with telemetry `fw_error = "chunk timeout"` (`8_*.png`). The hub stayed on 1.2.0.
- This matches the attempt to go back to the old 1.1.0 package: CoreIOT showed `Database error` whenever the 1.1.0 package was selected for the device. The hub asked for firmware chunks (`v2/fw/request/.../chunk/0`) and got no answer after 3 retries of 10 s (`firmware/hub/src/ota.cpp`: `chunk timeout`). The most likely explanation is that CoreIOT could not read the stored 1.1.0 binary; it is **not confirmed** (no access to server logs) and the table does not show which package was targeted.
- The hub handled the failure correctly: it aborted, kept running 1.2.0 and reported FAILED with the reason. Runs 3 and 4 were done with newly uploaded packages (1.2.0, 1.3.0) and succeeded.

## Files

- `1_ota_packages.png`, `2_before_fw_1.1.0.png`, `3_after_fw_1.2.0.png`, `4_telemetry_updated.png`, `5_assigned_firmware.png`, `6_fw_state_history.png`: run 2.
- `7_fw_state_history_runs_AB_page1.png`, `8_fw_state_history_runs_AB_page2_with_failed_attempt.png`: runs 3 and 4 and the failed attempt.
- Clips (phone video of the hub status LED and the CoreIOT screen), on Google Drive:
  - Run 2 (1.1.0 -> 1.2.0, blue -> purple): https://drive.google.com/file/d/1WUFqntbTXVJLOmNenJc5U9vSBY5IX9zn/view?usp=drivesdk
  - Run 3 (1.2.0 -> 1.3.0, purple -> cyan): https://drive.google.com/file/d/1TUIKAMq-XrJx0taTg1cfC6I_XvQzPR4a/view?usp=drivesdk
  - Run 4 (1.3.0 -> 1.2.0, cyan -> purple): https://drive.google.com/file/d/1QnE1tXvIy1vzuw8pp-jBLaCqCD9fEGkv/view?usp=drivesdk
  - TODO: check that each link opens for someone outside the team ("Anyone with the link can view") before submitting.
