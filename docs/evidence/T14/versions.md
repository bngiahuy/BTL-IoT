# OTA binaries (T14 / D7)

Title for every package: `smarthome-hub`. Device profile: `smarthome-hub-profile`. Status LED colour when connected to CoreIOT identifies the running version.

| Version | File | LED colour | Size (bytes) | SHA-256 | Notes |
|---|---|---|---|---|---|
| 1.0.0 | `firmware/hub/ota/firmware-1.0.0.bin` | green `0x00FF00` | 828736 | `f6713e0d20caab799b04d23602096ccddab0ab9f07b349e85875c534872fcf3f` | First image, flashed by USB (two-slot partition table `default_8MB.csv`) |
| 1.1.0 | `firmware/hub/ota/firmware-1.1.0.bin` | blue `0x0000FF` | 828736 | `68c4376110d86f71d921a7d0fcecc875bee41595ca05c0df4d76cdcfa5458bf2` | First OTA update from CoreIOT (2026-11-24, 83 s) |
| 1.2.0 | `firmware/hub/ota/firmware-1.2.0.bin` | purple `0xAA00FF` | 845360 | `c56c219c2d814f42c37c363019e9f0b5628d5132e7fbc7d26f6f221367455c97` | Built 2026-12-11 from the current source (`FW_VERSION "1.2.0"`). MD5 `d91ed84e04b31b6475d0157c88a8ff26` |
| 1.3.0 | `firmware/hub/ota/firmware-1.3.0.bin` | cyan `0x00FFFF` | 845360 | `76fa81ef575765b24d49430059a2c3622c8ece62984e28febb207ebc47b60165` | Built 2026-12-11 from the same source as 1.2.0 with only `FW_VERSION "1.3.0"` and the LED colour changed, to repeat the OTA test (M-11) without using the 1.1.0 package. MD5 `d0acd653779fd8756562ce0ea8e2a6ee`. `pins.h` in the repo stays at 1.2.0 |

App slot size 3342336 bytes (build report); 1.2.0 uses 25.3 % flash and 37.3 % RAM.

TODO(evidence): for each OTA run add the CoreIOT package screenshot, the `fw_state` history, the serial `[OTA]` log and the LED clip (see `ota_runs.md`).
