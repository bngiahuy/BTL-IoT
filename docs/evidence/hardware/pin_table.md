# Pin table (from `firmware/hub/include/pins.h` and `firmware/node/src/main.cpp`)

| Board | Part | Signal | GPIO | Note |
|---|---|---|---|---|
| Node | DHT20 | I2C SDA | 11 | `Wire.begin(11, 12)` |
| Node | DHT20 | I2C SCL | 12 | |
| Hub | INMP441 microphone | I2S SCK | 7 | |
| Hub | INMP441 microphone | I2S WS | 8 | |
| Hub | INMP441 microphone | I2S SD | 9 | |
| Hub | Fan | control | 10 | port D8-D7 (D7), active HIGH |
| Hub | Neopixel light, 4 LEDs | data | 18 | port D10-D9 (D9), brightness 100/255 |
| Hub | Status LED (on board) | Neopixel | 45 | colour shows the state and the firmware version |

Block diagram: `wiring_block_diagram.png` (made by `make_wiring_diagram.py`).

TODO(evidence), to fill in from the real hardware:
- Power and ground wires (3V3 or 5 V, GND) of each part, and the circuit that drives the fan (module or transistor), as the team really wired it.
- INMP441 pins not in the code (L/R select, power).
- Photos of the node and the hub with the parts attached.

## Photos
| File | What it shows |
|---|---|
| `2026-12-11_hardware_overview.jpg` | Overview (2026-12-11). Top right (blue case, USB cable to the laptop): the node with the DHT20 module connected by a 4-wire cable. Centre-left (blue case): the hub with three modules on 4-wire cables: the fan module (yellow propeller) and the 4-LED RGB light module, plus the INMP441 microphone held in the hand, connected with loose jumper wires. The hub shows its status LED lit |
| `2026-12-11_node_closeup.jpg` | Node close-up: YoloUNO in a blue case with its expansion board, powered over USB from the laptop; the DHT20 module is connected by a 4-wire cable to a white connector of the I2C group on the left of the board (the connector at the bottom of that column appears to be the one labelled I2C1; check against the board) |
| `2026-12-11_hub_closeup.jpg` | Hub close-up: YoloUNO in a blue case, powered over USB-C; the Mini Fan module (top right) and the RGB light module are connected by 4-wire cables, and several loose jumper wires (blue, green, purple, grey, white) go from the board headers to the modules |
