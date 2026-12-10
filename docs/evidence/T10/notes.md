# T10 evidence: local monitoring and control UI of the PC gateway

| File | What it shows |
|---|---|
| `2026-12-11_gateway_ui.png` | Gateway page at `http://localhost:5000` (address bar visible): hub and sensor online, temperature 25.4 degC, humidity 55 %, fan and light switches, chart of the last minutes, voice log (empty), hub info (firmware 1.2.0, uptime 17 min) |

Source: `gateway/gateway.py` (Flask, page `PAGE`), redesigned 2026-12-11. Unit tests: `../T08/2026-12-11_pytest_gateway.txt` (25 passed).

The screenshot was taken with the browser zoomed out, so the text is small; a Chrome notification bar is visible at the top. Retake at 100 % zoom if the report needs a sharper figure.

Clip (recorded 2026-12-11, control through the gateway page): https://drive.google.com/file/d/1i67IF7GK1BPrkkulPP4Hko6uDOsd8Zj4/view?usp=drivesdk
Planned content: switch the light on the gateway page and the real light on the hub. The assistant has not seen the clip: confirm what it shows and that Drive sharing is "Anyone with the link".

Bug found and fixed while preparing this clip: the page switch jumped back after a click because `/api/state` returned the value cached before the command (gateway polls the hub every 5 s). `api_control` now updates the cache at once; regression test `test_ui_control_updates_cached_state_at_once`.

Related: `../T08/2026-12-11_child_device_telemetry.png` (data through the gateway on CoreIOT).
