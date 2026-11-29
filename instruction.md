# Voice model: how the team records, trains and hands it over

One model, trained by the team, serves **both** voice paths:

| Path | Audio from | Where the model runs |
|---|---|---|
| Hub mic | INMP441 on the hub | on the hub (ESP32-S3, TinyML) |
| Phone | phone mic → gateway page 🎤 | gateway forwards the audio to the hub → **same model on the hub** |

So both paths are TinyML on the edge device, and the Google STT that is there now is dropped (or kept only as a fallback). Claude does the integration (J4) once the model is ready.

## 0. What runs today (stand-in, no trained model)

Nothing has been trained yet, and no dataset exists: the test clips were deleted. Today both mics work through a **stand-in** that uses Google speech recognition on the PC instead of a model:

| Path | How it works now | Needs internet |
|---|---|---|
| 🎙 Hub mic | Hub listens all the time. When the sound rises above the room noise it keeps 2 s of audio; the gateway fetches it (`/api/utterance`), Google STT turns it into Vietnamese text, and the gateway matches "bật/tắt" + "đèn/quạt" | yes |
| 📱 Phone | 🎤 button records 3 s → `/api/voice_audio` → Google STT → same matching | yes |

Tested 2026-11-27: bật/tắt đèn and bật/tắt quạt all work from the hub mic. This is **not TinyML** and does not count for T04/T05. All the stand-in code is tagged `MIC_STT` (`grep -rn MIC_STT`). Claude removes it in J4 once your model exists.

**Mic check before recording:** flash the capture firmware, replug, then run `python mic_echo.py --port COM5`. It records, shows the level, and plays the take back. A healthy mic peaks around 1000 in silence and 3000–20000 when you speak.
- `BROKEN` (stuck at 32768) or `DEAD` (all zeros) means a loose or wrong mic wire.
- Push the jumpers in firmly; they came loose once already.

Labels (exactly these names, everywhere): `bat_den`, `tat_den`, `bat_quat`, `tat_quat`, `noise`, `unknown`.

---

## 1. Record the hub-mic clips

Setup, once per PC:
```powershell
cd firmware/hub
pio run -e capture -t upload --upload-port COM5
```
Then **unplug and replug the hub**.
```powershell
cd tools/audio
..\.venv\Scripts\activate
```

Per speaker (at least 3 people; use `spk1`, `spk2`, … — never real names):
```powershell
python collect.py --port COM5 --speaker spk1 --session s1 --auto 40 --count 200 --labels bat_den tat_den bat_quat tat_quat
```
```powershell
python collect.py --port COM5 --speaker spk1 --session s1 --auto 60 --count 100 --labels noise unknown
```

- Commands: say the word once, wait about 2 s, then repeat. The script cuts the clips.
- `noise`: room sound, the fan running, typing, a TV. `unknown`: other speech and other Vietnamese words, especially similar ones (bật quá, đến, tắt điện…).
- Vary the distance (0.5 / 1 / 2 m), the speed and the loudness. Record some takes with the fan on.
- Target per label: **≥ 150 clips per speaker**, about the same number for every label.

## 2. Record the phone clips

The phone path uses the same model, so the model must also hear phone audio. Each speaker records one take per label on their phone, in any recorder app. Say the word about every 2 s for 1–2 minutes. Then:
```powershell
python import_phone.py --label bat_den --speaker spk1 --session p1 bat_den.m4a
```
Repeat for each label. Session names that start with `p` mark phone clips.

- Aim for **about 30 % of the training clips from phones**, from at least 2 different phone models.

## 3. Hold out a test set

- Record a separate session on another day or in another room: `--session t1` (hub) and `--session pt1` (phone). It should be about 20 % of the data.
- **Never** train on the t1/pt1 clips. They are for the accuracy numbers in the report (M-07).

## 4. Clean up

- Listen to a few clips of every label. Delete clips that are only hiss (peak around 1000), cut off, or have the wrong word.
- Write `tools/audio/dataset/README.md`: clip counts per label, speaker and session, plus `AUDIO_GAIN_SHIFT = 15`.
- WAVs stay out of Git. Share the `dataset/` folder on a drive.

## 5. Train in Edge Impulse

1. Sign up at edgeimpulse.com and create a project named `smarthome_voice`.
2. **Data acquisition → Upload data**:
   - Upload the s* and p* clips as **Training** and the t1/pt1 clips as **Testing**.
   - Set the label to "infer from filename". The label is the text before the first dot.
3. **Create impulse**:
   - Time series: window **1000 ms**, stride 250 ms, frequency **16000 Hz**, zero-pad on.
   - Processing block: **Audio (MFCC)**.
   - Learning block: **Classification**.
4. **MFCC**: keep the defaults, then **Generate features**. Check that the feature explorer separates the classes.
5. **Classifier**:
   - About 100 epochs, learning rate 0.005.
   - Turn on **Data augmentation** (add noise, mask time bands).
   - Use the default 1D-conv network.
6. **Model testing → Classify all**. Targets:
   - **≥ 90 %** accuracy overall.
   - Little confusion between `bat_*` and `tat_*`.
   - Check the phone (pt1) clips separately. If they score much lower, add more phone clips and retrain.
7. If bật and tắt keep getting confused:
   - Record more of those clips first.
   - If that doesn't help, choose more distinct words (guide §7.11.7) and rename the labels everywhere.
8. **Deployment**:
   - Choose **Arduino library**, **Quantized (int8)**, EON Compiler on.
   - Build, then rename the download to **`smarthome_voice_v1.zip`**.
9. Take screenshots for the T05 evidence (`docs/evidence/T05/`):
   - the data split
   - the impulse
   - the MFCC feature explorer
   - the training accuracy and loss
   - the confusion matrix (validation and test)
   - the on-device performance estimate (RAM, flash, latency)

## 6. Hand over to Claude (J4)

Name the Edge Impulse project **`smarthome_voice`**. The code expects the header `smarthome_voice_inferencing.h`, which comes from that name. Put `smarthome_voice_v1.zip` in the project folder and tell Claude.

The TinyML code is already written (hub inference loop, phone → hub route, gateway forwarding), switched off until the model exists. Claude then only has to:
1. Unzip the export, switch the model on, build, flash and test both mics.
2. Tune the confidence threshold, remove the Google stand-in, then ship firmware 1.2.0 by OTA.
3. Help measure M-07..M-09.

To retrain later, give the next export a new name (`smarthome_voice_v2.zip`), and Claude bumps the firmware version.

---

## 7. Test the voice paths and record the results

### 7.1 Which mic heard it

The gateway page (`https://<PC-IP>:5000`) has a **Voice test log** table. Each row shows:
- **📱 Phone mic**: what the phone recording was heard as, and what the gateway did with it.
- **🎙 Sensor mic (hub)**: what the hub mic was heard as. Today that is Google's text; after J4 it is the model's label and confidence.

For each mic:
- Say every command 10 times at 0.5 m, 1 m and 2 m.
- Note correct / wrong / missed. That is M-07.
- Screenshot the log table for the evidence.

### 7.2 No-internet test (offline)

| Step | Do this | Expected |
|---|---|---|
| 1 | Unplug the router's **internet cable** (WAN). Leave the router on. | Wi-Fi stays up; CoreIOT shows the hub as inactive |
| 2 | Say "bật đèn" near the hub | Before J4: nothing, because the stand-in needs Google. After J4: light turns on and the LED flashes blue. **Works offline: TinyML on the hub** |
| 3 | Press 🎤 on the phone page | Before J4: "recognition failed" (Google STT needs internet). After J4: works, because the hub's model does the recognition |
| 4 | Buttons on `http://<hub-IP>/` and on the gateway page | Still work (local network) |
| 5 | Turn the router **off completely** and say "tắt đèn" near the hub | After J4: still works: the hub mic does not need Wi-Fi at all. Phone and web pages cannot reach the hub |
| 6 | Plug everything back | Within about 30 s the hub reconnects to CoreIOT; the dashboard updates |

Run this test only after J4. Film steps 2 and 5 with the router lights visible. This is the evidence that the hub mic works offline.
