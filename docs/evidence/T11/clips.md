# Demo clips for T11 (dashboard control) and T12 (auto fan)

| Clip | Content | Link |
|---|---|---|
| `T11_T12_dashboard_switch_and_autofan` | One recording with both parts: (1) fan switched on and off from the CoreIOT dashboard (T11); (2) auto fan: threshold changed in the dashboard, fan turns on and off by itself through the rule chain (T12) | https://drive.google.com/file/d/1c7s9PLFDJ70pq_HNDSY61xPzOAwu0aIy/view?usp=drivesdk |

Recorded: 2026-12-11 (the exact start time is not noted).

Settings used in the auto-fan part (from the team, by memory):
- Fan on: `tempThreshold = 25` (room temperature about 27 degC, above the threshold).
- Fan off: `tempThreshold = 29`.
- `tempHysteresis = 1` (from the team). Consistent with the clip: fan off needs temperature below `29 - 1 = 28`, and the room was about 27.4 degC.
- After filming the values should be back to 30 / 2 / `autoFan = true` (to be confirmed).
- Clock times of the threshold change and of the fan start were not noted, so M-06 (rule trigger delay) is not measured from this clip.

TODO(evidence):
- Check the Drive sharing setting is "Anyone with the link" (open the link in a private window).
- Related files: `../T12/timeline_2026-12-11.md`, `../../../coreiot/rule_chain_smarthome.json`, `../../../coreiot/dashboard_smart_home.json`.
