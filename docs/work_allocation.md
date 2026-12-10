# Work allocation for the 3 members (plan from 2026-12-11)

Replace A, B and C with the names. This is the split of the work that is left and of who owns and explains each part. The final "Bảng phân công công việc" in the report must state what each person really did: edit it if the real work differs.

## Areas

| | Member A: hardware and firmware | Member B: CoreIOT cloud | Member C: gateway, integration and report |
|---|---|---|---|
| Factors owned | T06 (1.5), T07 (1.0), T14 firmware side | T11 (1.0), T12 (1.0), T13 (0.5), T14 cloud side (OTA packages, assignment, status) | T08 (1.0), T10 (1.0), N-items if any |
| Folders to commit | `firmware/`, `docs/evidence/T06`, `T07`, `hardware`, `docs/hub-api.md` | `coreiot/`, `docs/evidence/T11`, `T12`, `T13`, `T14` | `gateway/`, `tools/`, `docs/evidence/T08`, `T10`, `measurements/`, `README.md`, report |
| Must be able to explain at the oral exam | ESP-NOW and channel scan, hub REST API and web page, OTA flow in `ota.cpp`, pins, partition table | Dashboard widgets, rule chain (hysteresis logic), alarm and notification, OTA package and `fw_state` | Gateway Gateway-API topics, aggregation, the local UI, how the measurements were taken |

## Remaining tasks

| Task | Owner | Notes |
|---|---|---|
| M-03 channel recovery (restart node, time until data resumes) | A | needs power-cycling the node |
| M-02 loss against distance (1, 3, 5, 10 m and through a wall) | A | about 9 min per point |
| M-12 2 h soak | A | script `tools/measure_stability.py soak`, laptop must stay awake |
| M-01 DHT20 accuracy | A | needs a reference thermometer; skip and say so if none |
| Wiring diagram: power, GND, fan driver, INMP441 extra pins | A | fill the TODO in `docs/evidence/hardware/pin_table.md` |
| M-06 auto-fan delay (threshold change to fan on) | B | note the clock times, see `docs/evidence/T11/clips.md` |
| Check Drive links open in a private window | B | all clips |
| Report chapters on CoreIOT: dashboard, rule chain, alarm, notification, OTA | B | |
| Repeat M-04, M-05, M-10, M-14 on firmware 1.2.0 | C | optional |
| Report: cover, assignment table, self-assessment tables, intro, gateway chapter, measurements chapter, conclusion, references, AI-use appendix | C | needs the group data |
| README for the repository (how to build, run, evidence index) | C | |
| Demo video 5 to 10 min: one scene per feature, each owner speaks for their scenes | all | order: A hardware and node, hub web, OTA; B dashboard, auto-fan, alarm; C gateway |
| Report chapters on hardware, ESP-NOW and hub | A | |
| Repository: create the GitHub repo, add the two others, push | C | each member commits and pushes only their folders with their own account |
| PDF export and file name `[class code]_[group code]_BaoCaoIoT.pdf` | C | |

## Rules for the commits

- One account per member, commits made from that member's own computer or account. No changed commit dates.
- Small commits with clear messages (for example `hub: serve the new web page`, `coreiot: export rule chain`).
- Never commit `secrets.h`, `.env`, the OTA `.bin` files (they contain the Wi-Fi password and the token) or screenshots that show a token.
- Say in the README that the first period was developed on local machines and the repository was created on 2026-12-11.

## Optional if time is left (any member)
- Voice with TinyML (T04, T05, N02): dataset recording, training, export, then the hub firmware. Not needed for the 8-point cap.
