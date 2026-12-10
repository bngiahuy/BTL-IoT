# Evidence

One folder per factor. Name files `<date>_<what>.<ext>` (e.g. `2026-11-24_dashboard_normal.png`). Link each file from the report's self-assessment table and the M-xx result table. Never commit tokens or Wi-Fi passwords: crop or blur screenshots.

| Folder | Contents to save |
|---|---|
| `T11/` | Dashboard screenshots (normal, alarm); switch-control clip with the real device in frame; dashboard JSON |
| `T12/` | Rule chain screenshot and JSON; clip temperature up -> fan on; alarm list; serial `[RPC] setFan` lines |
| `T13/` | Notification screenshot with time, matching alarm |
| `T07/` | Phone screenshots and clip; offline proof (Internet disconnected); `/api/status` response |
| `T06/` | Node and hub serial logs; unplug/replug clip; packet-loss table (M-02, M-03) |
| `T04_N02/` | Clip (video + sound) of the four commands; serial `[KWS]` logs; accuracy and latency tables (M-07..M-09) |
| `T05/` | Dataset statistics, training log, accuracy / confusion matrix, exported model |
| `T14/` | OTA package screenshot, status transitions, serial `[OTA]` log, before/after clip (3 runs) |
| `T08_T10/` | Child device screenshot, RPC-via-gateway clip, UI screenshots, gateway log |
| `common/` | Photo of assembled hardware, wiring diagram, repository link, demo video link |
| `measurements/` | Raw data for M-01..M-14 (CSV, logs) |

## Checklist

- [ ] T11 dashboard normal + alarm, switch clip, JSON exported to `coreiot/`
- [ ] T12 rule chain screenshot + JSON, auto-fan clip, alarm list
- [ ] T13 notification screenshot with time
- [ ] T07 phone screenshots, offline proof, `/api/status`
- [ ] T06 serial logs, unplug clip, loss table
- [ ] T04 / N02 four-command clip, `[KWS]` logs, accuracy + latency
- [ ] T05 dataset stats, training log, confusion matrix, model file
- [ ] T14 three OTA runs with screenshots and logs
- [ ] T08 / T10 child device, RPC via gateway, UI, log
- [ ] Hardware photo, wiring diagram, repo link
- [ ] M-01..M-14 table filled in report section 4
- [ ] Demo video (<= 10 min, scenes per guide 9.2)
