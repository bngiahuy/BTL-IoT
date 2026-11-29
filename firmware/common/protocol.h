#pragma once
#include <stdint.h>

// ESP-NOW packet node -> hub. Packed so both boards agree on the byte layout.
enum MsgType : uint8_t { MSG_HELLO = 1, MSG_SENSOR = 2 };

struct __attribute__((packed)) NodePacket {
  uint8_t  type;       // MsgType
  uint8_t  nodeId;
  uint16_t seq;        // increments on every packet (used for loss statistics)
  int16_t  tempX100;   // temperature * 100
  uint16_t humX100;    // humidity * 100
  uint8_t  flags;      // bit0: sensor read error
};
