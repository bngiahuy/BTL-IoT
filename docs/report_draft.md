# Báo cáo Bài tập lớn IoT: Smart Home (YoloUNO + CoreIOT)

> File nộp: `[ClassCode]_[GroupCode]_BaoCaoIoT.pdf`. Mọi `TODO(evidence)` phải được thay bằng số đo / ảnh / log thật trước khi nộp.

Nhóm: TODO (class, group, members). Repo: TODO(link). Video demo: TODO(link).

## 1. Giới thiệu

### 1.1 Đặt vấn đề
Hệ thống nhà thông minh nhỏ: đo nhiệt độ/độ ẩm phòng bằng một node không dây, điều khiển quạt và đèn bằng giọng nói, web cục bộ, dashboard CoreIOT, tự động bật quạt khi nóng, cảnh báo, cập nhật firmware từ xa và một gateway PC. Mục tiêu: nhiều thiết bị phối hợp, vừa mô hình kết nối trực tiếp (hub - CoreIOT) vừa mô hình gateway.

### 1.2 Danh sách chức năng
| ID | Chức năng | Factors | Layer |
|---|---|---|---|
| F1 | Đo khí hậu không dây (node -> hub) | T06 | Sensor + Communication |
| F2 | Điều khiển đèn/quạt bằng giọng nói, suy luận trên board | T04, T05, N02 | AI |
| F3 | Trang web giám sát/điều khiển trên hub | T07 | Communication / local UI |
| F4 | Dashboard cloud: giám sát và điều khiển từ xa | T11 | Cloud |
| F5 | Tự động bật quạt và cảnh báo | T12, T13 | Cloud |
| F6 | Cập nhật firmware từ xa | T14 | Cloud + Device |
| F7 | Gateway PC có giao diện cục bộ | T08, T10 | Gateway |
| F8 | Điều khiển bằng giọng nói qua điện thoại (trang gateway ghi âm 3 s, gateway nhận dạng vi-VN bằng dịch vụ Google, `POST /api/voice_audio`) | N02 / T10 | AI + Gateway |

### 1.3 Tài liệu tham khảo
1. ThingsBoard, MQTT Device API: https://thingsboard.io/docs/reference/mqtt-api/
2. ThingsBoard, Gateway MQTT API: https://thingsboard.io/docs/reference/gateway-mqtt-api/
3. ThingsBoard, OTA updates: https://thingsboard.io/docs/user-guide/ota-updates/
4. ThingsBoard Client SDK for Arduino (mẫu OTA qua MQTT): https://github.com/thingsboard/thingsboard-client-sdk
5. Espressif, ESP-NOW API reference (ESP32-S3): https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/network/esp_now.html
6. Datasheets: ESP32-S3-WROOM-1, INMP441, DHT20; pinout YoloUNO (do khoa/nhà cung cấp board).
7. PubSubClient, ArduinoJson, Adafruit NeoPixel / AHTX0, Flask, paho-mqtt: TODO(evidence: URL/phiên bản dùng, xem `platformio.ini`, `requirements.txt`).
8. TODO: công cụ TinyML dùng cho T05 (ví dụ Edge Impulse) và bản CoreIOT template/sample đã dùng.

(Đã kiểm tra liên kết: TODO. Cần >= 5 tài liệu; mục 1-5 là đủ nhưng phải xác minh link.)

### 1.4 Phần kế thừa và phần tự làm
- Kế thừa: mẫu MQTT/OTA của ThingsBoard SDK và ví dụ ESP-NOW của Espressif (ý tưởng); thư viện ở mục 1.3. TODO: liệt kê chính xác đoạn mã tham khảo và CoreIOT template.
- Tự làm: toàn bộ firmware hub/node, gateway, công cụ thu dữ liệu giọng nói, cấu hình dashboard/rule chain. TODO(chi tiết).

## 2. Phân tích hệ thống

### 2.1 Ánh xạ chức năng - yếu tố công nghệ
| Code | Điểm | Yếu tố | Cách hiện thực | Layer |
|---|---|---|---|---|
| T11 | 1.0 | Template, dashboard, giám sát và điều khiển từ xa | Dashboard `Smart Home`: card, chart, switch RPC, alarm | Cloud |
| T12 | 1.0 | RuleChain | Tự bật/tắt quạt (ngưỡng + hysteresis) | Cloud |
| T13 | 0.5 | Thông báo khi vượt ngưỡng | Alarm `HighTemperature` -> notification | Cloud |
| T07 | 1.0 | Web server trên thiết bị | Trang LittleFS + REST trên hub | Communication |
| T06 | 1.5 | ESP-NOW | Node -> hub | Communication |
| T04 | 1.0 | AI suy luận trên thiết bị | KWS (mô hình Edge Impulse, int8) chạy trên ESP32-S3, nghe liên tục từ mic INMP441; 4 lệnh + 2 lớp `noise`/`unknown` | AI |
| T05 | 1.0 | Công cụ thu dữ liệu, huấn luyện, xuất model | `env:capture` + `tools/audio/collect.py` + `import_phone.py` (thu dữ liệu), `augment*.py` (tăng cường), `upload_edge_impulse.py` + `ei_train.py` (huấn luyện, xuất thư viện Arduino) | AI |
| T14 | 2.0 | OTA | OTA qua MQTT (`v2/fw`) từ CoreIOT | Cloud + Device |
| T08 | 1.0 | Gateway PC | `gateway.py`, MQTT Gateway API, child `smarthome-room-1` | Gateway |
| T10 | 1.0 | UI giám sát/điều khiển trên gateway | Flask :5000 | Gateway |
| N02 | 1.0 (bonus) | Voice - Audio | Lệnh giọng nói -> đèn/quạt qua mic của hub (model TinyML) và qua mic laptop/điện thoại (trang gateway -> hub); đã đo mic hub và mic laptop, điện thoại chưa đo | AI |

Công thức: min(8; sum T) + Báo cáo (<= 2) + min(1; sum nâng cao). Core = 9.0 (trần 8), T08+T10 là dự phòng.

### 2.2 Kiến trúc
```
CoreIOT (Dashboard, RuleChain, Notification, OTA)
   ^ MQTT trực tiếp                  ^ MQTT Gateway API
YoloUNO #1 HUB  <--HTTP-->  PC Gateway (Flask + MQTT)
   ^ ESP-NOW
YoloUNO #2 NODE (DHT20)
```
| Luồng | Đường đi | Giao thức | Factor |
|---|---|---|---|
| Đọc cảm biến | Node -> hub | ESP-NOW | T06 |
| Telemetry | Hub -> CoreIOT | MQTT | T11 |
| Điều khiển dashboard | CoreIOT -> hub | MQTT RPC | T11 |
| Auto fan | RuleChain -> hub | MQTT RPC | T12 |
| Cảnh báo | RuleChain -> người dùng | Notification | T13 |
| Giọng nói | Mic -> hub -> actuator | I2S, on-device | T04, N02 |
| Điều khiển cục bộ | Trình duyệt -> hub | HTTP | T07 |
| Cập nhật firmware | CoreIOT -> hub | MQTT (v2/fw) | T14 |
| Tổng hợp | Hub -> gateway -> CoreIOT | HTTP, Gateway API | T08 |

### 2.3 Mô hình dữ liệu
Telemetry: `temperature, humidity, node_online, pkt_loss_pct, light, fan, last_cmd, last_cmd_conf, last_cmd_src, wifi_rssi, uptime_s`. Client attrs: `fw_version, model_version, ip, mac`. Shared attrs: `tempThreshold`(30; thử nghiệm auto fan dùng 29), `tempHysteresis`(2; thử nghiệm dùng 0.8), `autoFan`(true), `kwsThreshold`(0.65). RPC: `setFan, setLight, getFan, getLight`. Nhãn giọng nói: `bat_den, tat_den, bat_quat, tat_quat, noise, unknown`.

## 3. Hiện thực

### 3.1 Phần cứng
YoloUNO x2, DHT20 (I2C), INMP441 (I2S: SCK 7, WS 8, SD 9), quạt (GPIO 10, cổng D8-D7), đèn Neopixel 4 LED (GPIO 18, cổng D10-D9, `LIGHT_BRIGHTNESS` 10: đèn đang bật làm nhiễu mic INMP441, độ sáng 10 đưa nhiễu về gần mức nền; xem 3.5), INMP441 nối chân header 4/5/6, DHT20 trên I2C1 của node, LED trạng thái GPIO 45 (`firmware/hub/include/pins.h`). TODO(evidence): ảnh phần cứng, sơ đồ đấu dây, kết quả bring-up B1-B5.

### 3.2 Node (T06) - `firmware/node/src/main.cpp`
Đọc DHT20 mỗi 5 s, gửi `NodePacket` (`firmware/common/protocol.h`: type, nodeId, seq, tempX100, humX100, flags) tới MAC của hub; quét kênh khi mất hub (3 lần gửi lỗi) và lưu kênh bằng Preferences. Kết quả: 0 % mất gói với nhiệt độ đọc ~27 °C. TODO(evidence): log serial.

### 3.3 Hub (`firmware/hub/src`)
| Module | Vai trò |
|---|---|
| `sensors_rx.cpp` | Nhận ESP-NOW, tính `pkt_loss_pct` theo `seq`, `node_online` (timeout 30 s) |
| `actuators.cpp`, `state.cpp` | Quạt/đèn, nguồn lệnh (`voice/dashboard/web/rule/gateway`), trạng thái chung |
| `cloud.cpp` | Wi-Fi + MQTT (PubSubClient), telemetry 10 s, attributes, RPC, shared attributes |
| `web.cpp`, `data/index.html` | Web server T07, REST `/api/status, /api/fan, /api/light, /api/info`, mDNS `smarthome-hub.local` |
| `ota.cpp` | OTA T14: nhận `fw_title/fw_version/fw_size` qua shared attributes, tải chunk `v2/fw/response`, kiểm MD5/SHA256, báo `fw_state` |
| `kws.cpp` | Nhận diện lệnh giọng nói bằng model Edge Impulse: đệm vòng 1 s, phân loại mỗi 250 ms, quy tắc quyết định (ngưỡng `kwsThreshold` 0.65, 1 cửa sổ ≥ 0.80 hoặc 2 cửa sổ liên tiếp cùng nhãn), cooldown 1.5 s, bảo vệ mic chết (`rms < 5`). Vẫn giữ mock nhập qua serial để kiểm thử |
| `status_led.cpp` | Phản hồi LED |
| `capture.cpp` (`env:capture`) | Stream PCM qua USB serial cho thu dữ liệu |

### 3.4 CoreIOT (T11-T14)
Xem `coreiot/README.md`. Kết quả đã có: auto fan (ngưỡng 29, hysteresis 0.8, ngày 2026-11-24): quạt bật lúc 15:00:46 (29.09 °C), tắt lúc 15:04:18 (27.71 °C). OTA 1.0.0 -> 1.1.0: QUEUED 15:09:43 -> UPDATED 15:11:06 (83 s), kiểm SHA-256; LED trạng thái xanh lá (1.0.0) -> xanh dương (1.1.0). TODO(evidence): ảnh dashboard (bình thường và alarm), JSON export, rule chain, notification, OTA package.

### 3.5 Giọng nói (T04, T05, N02)

**Dữ liệu (T05).** Thu bằng `tools/audio/collect.py` (mic hub, WAV 16 kHz mono 16-bit) và `import_phone.py` (ghi âm điện thoại). 6 nhãn: `bat_den`, `bat_quat`, `tat_den`, `tat_quat`, `noise`, `unknown`. Có 588 clip thật của 2 người nói (`spk1`, `spk2`), chia thành 521 clip huấn luyện và 67 clip kiểm tra (tập kiểm tra chỉ gồm clip thật, của một người nói, không bao giờ dùng để huấn luyện hay tăng cường):

| Nhãn | Huấn luyện (thật) | Kiểm tra (thật) |
|---|---|---|
| bat_den | 90 | 8 |
| bat_quat | 87 | 15 |
| tat_den | 87 | 6 |
| tat_quat | 77 | 8 |
| noise | 90 | 15 |
| unknown | 90 | 15 |

Các clip thật đều khá nhỏ tiếng (đỉnh khoảng 1 500–3 800), trong khi lời nói thực tế trước mic hub có rms 700–1 300 và đỉnh 6 000–9 000. Vì vậy dữ liệu huấn luyện được tăng cường hai lượt (chỉ trên tập huấn luyện): `augment.py` (đổi âm lượng 0.5–3 lần, dịch thời gian ±200 ms, đổi tốc độ 0.9–1.1, trộn nhiễu nền thật 10–25 dB SNR) và `augment_v2.py` (biến thể to đến mức bão hoà, dịch ±400 ms giữ nguyên từ trong cửa sổ, tốc độ 0.85–1.15 kèm đổi sắc phổ, nhiễu 5–25 dB, thêm mẫu "từ bị cắt" gắn nhãn `unknown`; tạo 2 932 clip). Tổng khoảng 5 500 mẫu huấn luyện trên Edge Impulse (project `smarthome_voice`). Dòng xử lý: MFCC (13 hệ số, khung 32 ms), phân loại mạng nơ-ron, lượng tử hoá int8, xuất thư viện Arduino (EON) vào `firmware/hub/lib/smarthome_voice`; kích thước vùng nhớ làm việc TFLite 6 572 byte, firmware hub hiện 931 792 byte. TODO(evidence): thời gian suy luận trên board (chưa đo riêng).

**Độ chính xác của model (Edge Impulse, `ei_train.py results`).**
- Tập validation (mẫu đã tăng cường, int8): 81.2 %. Nhầm lẫn lớn nhất là `unknown` bị đoán là `noise` (55/220 mẫu).
- Tập kiểm tra 67 clip thật (float32): 55.2 % tổng, nhưng **với 4 lệnh: 31/37 đúng (84 %)** (bật đèn 5/8, bật quạt 14/15, tắt đèn 5/6, tắt quạt 7/8). Phần còn lại của sai số là nhầm `noise` ↔ `unknown` (6/15 noise bị đoán là unknown; unknown chỉ đúng 4/15), không ảnh hưởng đến việc thi hành lệnh vì cả hai nhãn đều bị bỏ qua.

**Quy tắc quyết định trên thiết bị.** Ngưỡng `kwsThreshold` mặc định 0.65 (thuộc tính chia sẻ trên CoreIOT có thể ghi đè), riêng `tat_quat` hạ 0.15 vì điểm tin cậy của nhãn này thấp hơn; một cửa sổ có điểm ≥ 0.80 thì thi hành ngay, còn lại cần 2 cửa sổ liên tiếp cùng nhãn; sau mỗi lệnh chờ 1.5 s. Đường laptop/điện thoại là một cửa sổ 1 s do người dùng chủ động bấm, nên dùng ngưỡng thấp hơn 0.15. Ba thay đổi phần cứng/phần mềm rút ra từ thử nghiệm: (1) dây mic INMP441 lỏng làm mic trả về toàn số 0 và model đọc im lặng tuyệt đối là `bat_den` (0.78): firmware có bảo vệ mic chết; (2) đèn LED dây đang bật làm nhiễu mic (rms 300–1 700 so với nền khoảng 100), nên giảm `LIGHT_BRIGHTNESS` xuống 10; (3) tăng độ lợi mic (`AUDIO_GAIN_SHIFT` 16) làm kết quả tệ hơn (1/20), nên giữ 15.

**Kết quả đo trên thiết bị (một người nói, phòng yên tĩnh, cách mic 30–40 cm).** Xem bảng M-07 và `docs/evidence/measurements/` (`voice_test_*`, `phone_mic_*`, `loop_test_*`). Tiến trình cải thiện: model ban đầu 6/20 (30 %) → sau tăng cường dữ liệu lượt 2 và ngưỡng 0.65: 19/20 và 17/20 (85–95 %) lúc mic chưa nhiễu → sau khi nối lại dây mic và bật đèn: 12/20 và 14/20 → cấu hình cuối (độ sáng 10, quy tắc quyết định ở trên) **27/32 (84 %)**: bật đèn 7/8, tắt đèn 5/8, bật quạt 8/8, tắt quạt 7/8. Mic laptop qua gateway: 8/20 (40 %) với ngưỡng như mic hub, **15/20 (75 %)** sau khi hạ ngưỡng đường bấm-nói. Mic điện thoại (đo trên máy khác, 2 lượt × 20 lệnh): **33/40 (82.5 %)** model nhận đúng nhãn, hub chấp nhận 21/40 vì mic hub đứng gần nên thi hành trước; xem `docs/evidence/measurements/phone_mic_report_20261212.md`.

**Hạn chế.** Mẫu thử nhỏ (20–32 lệnh, một người nói); khi người nói liên tục trong 20 giây xuất hiện 3 lần kích nhầm; "bật điện/tắt điện" bị nhận thành "bật đèn/tắt đèn"; mô hình nhạy với mức nhiễu của mic; đường kiểm thử bằng loa phát clip thật chỉ đạt 9/37 vì thêm kênh loa và phòng (không đại diện cho người nói thật).

### 3.6 Gateway (T08, T10) - `gateway/gateway.py`
Poll hub 5 s qua HTTP, gộp 60 s (`*_avg`, `*_max`, `samples`, `fan`, `light`), gửi `v1/gateway/telemetry` cho thiết bị con `smarthome-room-1`, chuyển RPC `setFan/setLight/getFan/getLight` sang hub. UI Flask :5000 (`/api/state`, `/api/history`, `/api/control`, `/api/voice`). Với `GATEWAY_HTTPS=1` trang chạy https (chứng chỉ tự ký) để trình duyệt dùng nút mic: trình duyệt ghi âm 3 s gửi tới `POST /api/voice_audio`. Khi `VOICE_ON_HUB=1`, gateway giải mã (ffmpeg), lấy 1 giây to nhất, chuẩn hoá mức âm (đỉnh 8 000) và gửi cho hub (`POST /api/voice_pcm`) để chạy cùng model TinyML như mic hub; khi `VOICE_ON_HUB=0` thì dùng dịch vụ Google STT (cần Internet, không phải TinyML). Mỗi lượt ghi vào `/api/voice_log` (nhãn nghe được, độ tin cậy, chấp nhận hay từ chối) để đo (N02 / T10).

**Kết quả (2026-11-27):** thiết bị con `smarthome-room-1` nhận `temperature_avg/max`, `humidity_avg/max`, `samples`, `fan`, `light`; RPC `setFan` từ CoreIOT tới thiết bị con đã tới hub; điều khiển trên UI cục bộ hoạt động; route giọng nói điện thoại đã thử từ PC. TODO(evidence): log gateway, ảnh telemetry thiết bị con, ảnh UI, thử trên điện thoại thật.

## 4. Đo đạc thử nghiệm

Mục tiêu là đề xuất; ghi số đo thật.

| ID | Chức năng | Quy trình | Metric | Mục tiêu | Ngày | Thiết lập | Kết quả | Đạt? | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| M-01 | Độ chính xác DHT20 | So với nhiệt/ẩm kế chuẩn, 3 điều kiện x 10 lần | Sai số TB | ±1 °C, ±5 %RH | | | | | TODO(evidence) |
| M-02 | Mất gói ESP-NOW theo khoảng cách | 200 gói tại 1, 3, 5, 10 m và qua tường; loss từ `seq` | Loss % | < 5 % đến 5 m | | Hai board gần nhau, nhiệt ~27 °C | 0 % mất gói (chưa đo theo khoảng cách) | Một phần | TODO(evidence) |
| M-03 | Phục hồi kênh ESP-NOW | Đổi kênh router, khởi động lại node | Thời gian | < 60 s | | | | | TODO(evidence) |
| M-04 | Trễ cảm biến -> dashboard | Thời điểm gửi vs timestamp CoreIOT | s | < 15 s | 2026-11-27 | Đổi trạng thái đèn, đo đến khi telemetry xuất hiện trên CoreIOT, 10 lần | 5.64–5.73 s (TB 5.68 s); hub gửi ngay khi đổi, trễ nằm ở pipeline lưu trữ của CoreIOT | Đạt | `docs/evidence/measurements/` `cloud_20261127.csv` |
| M-05 | Trễ dashboard -> actuator | Bấm switch đến khi quạt chạy | s | < 2 s | 2026-11-27 | RPC two-way `setLight` qua CoreIOT, 10 lần | Khứ hồi 633–751 ms (TB 0.68 s) | Đạt | `docs/evidence/measurements/` `cloud_20261127.csv` |
| M-06 | Rule auto fan | Từ vượt ngưỡng đến quạt chạy; tắt theo hysteresis | s | < 15 s | 2026-11-24 | Ngưỡng 29, hysteresis 0.8 | Bật 15:00:46 (29.09 °C), tắt 15:04:18 (27.71 °C); trễ bật chưa đo riêng | Một phần | TODO(evidence) |
| M-07 | Độ chính xác giọng nói | 4 lệnh x 20 lần x 3 điều kiện | Tỉ lệ đúng | >= 90 % (1 m yên tĩnh) | 2026-12-12 | Một người nói, phòng yên tĩnh, 30–40 cm; mic hub 32 lệnh; mic laptop qua gateway 20 lệnh; mic điện thoại chưa đo | Mic hub 27/32 (84 %); mic laptop 15/20 (75 %); điện thoại 33/40 đúng nhãn (82.5 %), hub chấp nhận 21/40 | Chưa đạt (84 % < 90 %); mẫu nhỏ, một người nói | `measurements/voice_test_20261212_151329.csv`, `phone_mic_20261212_152939.csv` |
| M-08 | Kích hoạt nhầm | 10 phút TV/hội thoại | Số lần | <= 1 | 2026-12-12 | Chỉ đo 20 s nói chuyện liên tục cạnh hub (chưa đo 10 phút TV) | 3 lần kích nhầm trong 20 s | Chưa đạt / chưa đo đủ | `measurements/voice_test_20261212_151329.txt` |
| M-09 | Trễ giọng nói | Hết câu đến actuator | s | < 1.5 s | | Chưa đo; thiết kế: phân loại mỗi 250 ms, quyết định sau 1–2 cửa sổ | | | TODO(evidence) |
| M-10 | Web cục bộ | Thời gian đáp `/api/status` và `POST /api/light`, 30 lần mỗi loại | ms | < 200 ms | 2026-11-27 | PC và hub cùng Wi-Fi | GET TB 36 ms (14–56); POST TB 41 ms (20–67); 0 lỗi. Chưa thử khi mất Internet | Đạt (phần đo) | `docs/evidence/measurements/` `local_20261127_211802.csv` |
| M-11 | OTA | 3 lần 1.0.0 -> 1.1.0 -> 1.2.0 | Thành công, thời gian | 3/3 | 2026-12-11 | CoreIOT, profile `smarthome-hub-profile` | 3 lần thành công, 31–32 s mỗi lần (TB 31.3 s); lần 1.0.0 -> 1.1.0 ngày 24/11: 83 s | Đạt, kèm ghi chú (một lần thử lỗi với gói 1.1.0) | `docs/evidence/T14/ota_runs.md` |
| M-12 | Ổn định 2 h | Bật/tắt định kỳ | Reset, rớt MQTT | 0 reset | | | | | TODO(evidence) |
| M-13 | Nguồn | Relay đóng cắt khi Wi-Fi hoạt động, 20 chu kỳ | Reset | 0 | 2026-12-11 | 20 chu kỳ bật/tắt quạt (40 lệnh, 2 s mỗi trạng thái) khi Wi-Fi và MQTT hoạt động; dự án dùng module quạt, không phải relay | 40/40 lệnh được trả lời, trạng thái khớp sau mỗi lệnh, 0 reset, 0 lỗi | Đạt | `measurements/m13_cycles_20261211_222650.csv`, `.txt` |
| M-14 | Gateway | Giá trị gộp vs hub; RPC qua gateway | Khớp, s | Khớp, < 3 s | 2026-11-27 | Hub 192.168.0.48, gateway trên PC | Thiết bị con nhận đủ khóa gộp; RPC `setFan` tới hub; điều khiển qua gateway TB 88 ms (52–122, 30 lần) | Đạt (thiếu đo RPC cloud qua gateway) | TODO(evidence) |

## 5. Kết luận
TODO: kết quả đạt được so với mục tiêu (dựa trên bảng mục 4). Hạn chế đã biết: ESP-NOW phụ thuộc kênh Wi-Fi của router; tải relay/quạt có thể gây reset nếu dùng chung nguồn 3.3 V; nhận diện giọng nói mới đạt 84 % (mic hub) và 75 % (mic laptop) trên mẫu nhỏ, chưa đạt mục tiêu 90 %, còn kích nhầm khi nói chuyện liên tục và nhạy với nhiễu của đèn LED; API hub không xác thực; mDNS không ổn trên một số máy Windows. Hướng phát triển: TODO (ví dụ T09/T15, model tốt hơn, TLS).

## 6. Hướng dẫn sử dụng mã nguồn
Xem `HANDOFF.md` (hướng dẫn từng bước chạy lại toàn bộ trên máy khác, kèm bài test giọng nói) và `README.md` ở gốc repo (cài đặt, `secrets.h`/`.env`, flash hub/node, gateway, thu dữ liệu giọng nói, build OTA, test) và `coreiot/README.md` (cấu hình CoreIOT).

## Phụ lục A. Bảng tự đánh giá công nghệ
| Code | Chức năng | Hoàn thành? | % (đề xuất, sửa theo thực tế) | Link evidence |
|---|---|---|---|---|
| T11 | Dashboard CoreIOT | TODO | TODO | `docs/evidence/T11/` |
| T12 | RuleChain auto fan | TODO | TODO | `docs/evidence/T12/` |
| T13 | Notification | TODO | TODO | `docs/evidence/T13/` |
| T07 | Web server trên hub | TODO | TODO | `docs/evidence/T07/` |
| T06 | ESP-NOW | TODO | TODO | `docs/evidence/T06/` |
| T04 | TinyML trên thiết bị | Model Edge Impulse chạy trên hub; 84 % (27/32) trên mic hub, chưa đạt 90 % | TODO | `docs/evidence/T04_N02/` |
| T05 | Tool thu dữ liệu/huấn luyện/xuất model | Có đủ thu, tăng cường, huấn luyện, xuất model; chưa có log thời gian suy luận | TODO | `docs/evidence/T05/` |
| T14 | OTA | TODO | TODO | `docs/evidence/T14/` |
| T08 | Gateway PC | TODO | TODO | `docs/evidence/T08_T10/` |
| T10 | UI gateway | TODO | TODO | `docs/evidence/T08_T10/` |
| N02 | Voice - Audio | Mic hub và mic laptop đã đo; mic điện thoại chưa đo | TODO | `docs/evidence/T04_N02/` |

Điểm tự claim: TODO (chỉ tính phần có evidence).

## Phụ lục B. Bảng phân công
| Thành viên | MSSV | Nhiệm vụ | Factors | Đóng góp (%) |
|---|---|---|---|---|
| TODO | TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO | TODO |

Mỗi thành viên commit phần việc của mình và phải giải thích được phần đó khi vấn đáp.

## Phụ lục C. Phạm vi sử dụng công cụ AI
TODO: nêu rõ công cụ AI nào (ví dụ Claude Code) đã hỗ trợ phần nào (ví dụ: sinh khung firmware, gateway, công cụ thu dữ liệu, tài liệu), phần nào do nhóm tự viết/kiểm tra, và cách nhóm kiểm chứng kết quả.
