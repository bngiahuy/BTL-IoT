#pragma once
#include "state.h"
void actuatorsBegin();
// The only code that drives the fan and light. Every control path ends here.
bool setDevice(Device d, bool on, Source src);
// Voice label -> action. Returns true if the label was an accepted command.
bool applyCommand(const char *label, float confidence, float relax = 0);
// Confidence needed for one label: the shared kwsThreshold plus a per-command offset (the model is not equally
// sure about every command, measured on the hub mic 2026-12-12: tat_quat peaks ~0.64, bat_den / tat_den ~0.9+).
float kwsThresholdFor(const char *label, float relax = 0);
