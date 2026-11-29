# HANDOFF — Hướng dẫn chạy lại toàn bộ dự án Smart Home IoT trên máy khác

Tài liệu này dành cho người nhận gói mã nguồn (`IOT_Ass_code_*.zip`). Làm theo thứ tự từng phần. Mỗi phần ghi rõ **mục đích**, **lệnh**, **kết quả đúng** và **lỗi hay gặp**.
Tiếng Anh/Việt lẫn lộn là cố ý: lệnh và tên file giữ nguyên.

Ngày đóng gói: 2026-12-12. Phiên bản firmware hub: `1.2.0` (`firmware/hub/include/pins.h`).

---

## Chạy nhanh (nếu nhận file `IOT_Ass_READY_PRIVATE_*.zip`)

File READY đã có sẵn mã nguồn + cấu hình CoreIOT (host và token). Không cần sửa tay file nào.

1. Giải nén vào một thư mục, ví dụ `C:\IOT_Ass`. Cần **Python 3.10+** (python.org, tick *Add python.exe to PATH*) và Internet ở lần chạy đầu.
2. **Điều kiện bắt buộc:** máy này phải ở **cùng mạng Wi-Fi với hub**, và hub phải bật nguồn. Hub chỉ nối được Wi-Fi 2.4 GHz.
3. Bấm đúp **`START_HERE.bat`** rồi chọn:
   - **1 – Chạy gateway**: tự cài thư viện, tự tìm hub trong mạng, tự ghi `gateway\.env`, mở trang `http://localhost:5000`. Đây là bước làm cho "hệ thống chạy".
   - **2 – Nạp lại firmware cho hub** (cần cáp USB nối hub vào máy này): hỏi tên và mật khẩu Wi-Fi của nơi này, nạp, rồi quay lại bước 1. Thường **không cần**: xem "Đổi Wi-Fi cho hub" ngay dưới.
   - **3 – Test giọng nói trên mic hub** (cần cáp USB).
4. **Đổi Wi-Fi cho hub (không cần cáp, không cần nạp firmware):** hub của chủ dự án đang giữ Wi-Fi hotspot điện thoại. Ở nơi khác, cắm điện hub; sau khoảng **45 giây** không nối được Wi-Fi, hub tự phát mạng **`SmartHome-Hub-Setup`** (mật khẩu **`smarthome1`**). Dùng điện thoại nối vào mạng đó, mở **`http://192.168.4.1`**, chọn tên Wi-Fi 2.4 GHz của nơi bạn và nhập mật khẩu, bấm *Save and restart*. Hub lưu lại, khởi động lại và vào mạng mới (không bật lại cổng cài đặt nữa). Sau đó nối máy tính vào cùng Wi-Fi và chạy lựa chọn 1. Nếu 5 phút không ai dùng cổng cài đặt thì hub tự khởi động lại và thử Wi-Fi đã lưu. Muốn đổi sang mạng khác khi mạng cũ vẫn còn: nạp lại firmware bằng lựa chọn 2 (nếu Wi-Fi nạp bằng firmware khác với lần nạp trước thì nó được ưu tiên hơn Wi-Fi đã lưu từ cổng cài đặt).
5. Hub ở xa, không cùng mạng với máy này thì gateway không điều khiển được hub (gateway chỉ nói chuyện với hub trong mạng LAN).

Các mục bên dưới là bản chi tiết từng bước khi cần chạy tay hoặc xử lý lỗi.

---

## 0. Gói này có gì và KHÔNG có gì

**Có:** toàn bộ mã nguồn (firmware hub/node, gateway, tools), model giọng nói đã huấn luyện (`firmware/hub/lib/smarthome_voice`), file cấu hình CoreIOT (`coreiot/*.json`), tài liệu và toàn bộ số liệu đo (`docs/evidence/measurements/`).

**Dữ liệu giọng nói** (131 MB, các file `.wav` do chủ dự án thu) nằm ở gói riêng `IOT_Ass_dataset_*.zip`. Chỉ cần khi muốn huấn luyện lại. Giải nén vào `tools/audio/dataset/`.

**KHÔNG có (cố ý, vì là bí mật):**

| File | Chứa gì | Cách tạo lại |
|---|---|---|
| `firmware/hub/include/secrets.h` | Tên + mật khẩu Wi-Fi, host CoreIOT, token thiết bị hub | Mục 2.1 |
| `gateway/.env` | Token thiết bị gateway, địa chỉ hub, IP máy host | Mục 2.2 |
| `tools/audio/.env` | Khóa Edge Impulse (chỉ cần khi huấn luyện lại) | Mục 2.3 |
| `firmware/hub/ota/*.bin` | Bản build OTA (có nhúng mật khẩu Wi-Fi và token) | Build lại bằng `pio run -e hub` |
| `.venv/`, `.pio/`, `__pycache__/` | Môi trường, bản build | Tự tạo lại ở mục 1 |

**File riêng `IOT_Ass_SECRETS_PRIVATE_*.zip`** (chủ dự án gửi qua kênh riêng tư, không đưa lên GitHub, không gửi vào nhóm chat): chứa sẵn `secrets.h` và `gateway/.env` đã điền host CoreIOT (`app.coreiot.io`) và token hai thiết bị. Giải nén đè lên thư mục `IOT_Ass` rồi chỉ sửa Wi-Fi (`secrets.h`) và `HUB_URL` (`.env`). Nếu không có file này thì cần các giá trị sau (lấy trong CoreIOT: *Entities → Devices → chọn thiết bị → Copy access token*):
1. `COREIOT_HOST` (máy chủ MQTT của CoreIOT: `app.coreiot.io`, cổng 1883)
2. Token của thiết bị `smarthome-hub`
3. Token của thiết bị `smarthome-gateway`
4. (Chỉ khi huấn luyện lại) khóa API Edge Impulse của project `smarthome_voice`
5. Nếu cần xem dashboard: tài khoản CoreIOT của chủ dự án

Nếu người nhận KHÔNG có các giá trị trên thì vẫn chạy được phần **offline** (hub + trang web hub + test giọng nói trên chính hub), nhưng gateway và CoreIOT sẽ không kết nối cloud.

---

## 1. Chuẩn bị máy

Máy chạy Windows 10/11 (các lệnh dưới đây viết cho PowerShell). Linux/macOS: đổi đường dẫn `\` thành `/`, `.venv\Scripts\` thành `.venv/bin/`.

1. **Python 3.10 trở lên** (đã thử Python 3.14). Kiểm tra: `python --version`.
2. **PlatformIO Core** để build và nạp firmware: `pip install platformio` (hoặc cài extension PlatformIO trong VS Code).
3. **Driver USB**: board YoloUNO (ESP32-S3) hiện thành cổng COM qua cổng USB-C "native" (VID:PID `303A:1001`). Dùng cáp USB-C **có dữ liệu**. Xem cổng COM bằng Device Manager → Ports. Trong tài liệu này giả sử hub ở `COM5`; đổi cho đúng máy bạn.
4. Tạo môi trường Python cho từng thư mục (thư mục gốc dự án là `IOT_Ass`):

```powershell
cd IOT_Ass\gateway
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

cd ..\tools
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

   `tools/requirements.txt` đã gồm `numpy`, `pyserial`, `requests`, `paho-mqtt`, `imageio-ffmpeg`. Gateway không cần cài ffmpeg riêng vì dùng `imageio-ffmpeg`.

**Kiểm tra nhanh:** `gateway\.venv\Scripts\python.exe -c "import flask, requests, imageio_ffmpeg; print('ok')"` in ra `ok`.

---

## 2. Tạo các file bí mật

### 2.1 `firmware/hub/include/secrets.h`

Sao chép từ `secrets.h.example` rồi điền:

```c
#pragma once
#define WIFI_SSID      "tên Wi-Fi 2.4 GHz"
#define WIFI_PASSWORD  "mật khẩu Wi-Fi"
#define COREIOT_HOST   "<host CoreIOT>"
#define COREIOT_PORT   1883
#define DEVICE_TOKEN   "<token của smarthome-hub>"
```

Lưu ý: **ESP32 chỉ nối được Wi-Fi 2.4 GHz**. Điểm phát Wi-Fi của điện thoại (hotspot) phải bật chế độ 2.4 GHz ("Maximise compatibility" trên OnePlus). Mật khẩu Wi-Fi được nhúng vào firmware; đổi mạng thì phải nạp lại firmware (mục 4).

### 2.2 `gateway/.env`

Sao chép từ `gateway/.env.example` rồi điền:

```
COREIOT_HOST=<host CoreIOT>
COREIOT_PORT=1883
GATEWAY_TOKEN=<token của smarthome-gateway>
HUB_URL=http://<IP của hub>
CHILD_DEVICE_NAME=smarthome-room-1
GATEWAY_HTTPS=1
VOICE_ON_HUB=1
MQTT_BIND_ADDRESS=<IP Wi-Fi của máy host>
GATEWAY_LOCAL_HTTP_PORT=5000
```

Ý nghĩa các dòng quan trọng:
- `HUB_URL`: địa chỉ IP hub nhận được từ router (xem mục 3.2). Dùng IP, đừng dùng `smarthome-hub.local` vì Windows thường không phân giải được.
- `VOICE_ON_HUB=1`: giọng nói từ trình duyệt đi qua model TinyML trên hub (không dùng Google STT).
- `GATEWAY_HTTPS=1`: bật HTTPS (chứng chỉ tự ký) để điện thoại được dùng mic; trình duyệt sẽ báo "không an toàn", chọn tiếp tục.
- `GATEWAY_LOCAL_HTTP_PORT=5000`: khi bật HTTPS, mở thêm một cổng **HTTP thường chỉ cho `127.0.0.1`** để chính máy host mở `http://localhost:5000` không bị cảnh báo chứng chỉ (và để các script test gọi được).
- `MQTT_BIND_ADDRESS`: chỉ cần khi máy có 2 card mạng (ví dụ Ethernet công ty + Wi-Fi) và MQTT bị reset.

### 2.3 `tools/audio/.env` (chỉ khi huấn luyện lại)

```
EI_API_KEY=<ingestion key>
EI_STUDIO_KEY=<studio / API key>
```

---

## 3. Phần A — Chạy gateway (máy host)

**Mục đích:** gateway là chương trình trên PC: giao diện web điều khiển (cổng 5000), cầu nối hub ↔ CoreIOT, và nhận âm thanh từ mic trình duyệt/điện thoại chuyển cho model trên hub.

### 3.1 Điều kiện mạng (quan trọng nhất)

- Máy host và hub phải ở **cùng một mạng Wi-Fi**.
- Nếu muốn **điện thoại** dùng trang gateway: điện thoại cũng cùng mạng đó, và trên Windows mạng này phải được đặt là **Private** (Settings → Network & internet → Wi-Fi → tên mạng → *Network profile type* = Private). Ở chế độ **Public**, tường lửa Windows chặn mọi kết nối vào cổng 5000, điện thoại sẽ không mở được trang. Trên máy của chủ dự án điều này bị chặn (không có quyền admin), vì vậy phần "điện thoại" chưa đo được; xem mục 6.4.
- Nếu Windows từng hỏi "Allow Python through firewall" và đã bấm Cancel thì có sẵn 2 quy tắc chặn `python.exe`. Xoá chúng bằng PowerShell chạy quyền Administrator:
  `Get-NetFirewallRule -Direction Inbound -Action Block -DisplayName python.exe | Remove-NetFirewallRule`

### 3.2 Tìm IP của hub

Cách 1: xem log hub khi khởi động: dòng `[WEB] http://smarthome-hub.local (<ip>)`.
Cách 2: xem danh sách thiết bị trên router (tên `smarthome-hub`).
Cách 3: quét mạng (thay `192.168.0` bằng mạng của bạn):

```powershell
1..254 | ForEach-Object { $ip="192.168.0.$_"; try { $r = Invoke-RestMethod "http://$ip/api/status" -TimeoutSec 1; "hub=$ip" } catch {} }
```

### 3.3 Chạy

```powershell
cd IOT_Ass\gateway
.venv\Scripts\python.exe gateway.py
```

**Kết quả đúng:** console in các dòng `GET /api/state ... 200`; mở `http://localhost:5000` thấy nhiệt độ/độ ẩm, nút bật tắt, nút mic. Kiểm tra bằng:

```powershell
curl http://127.0.0.1:5000/api/state
```

Phải trả JSON có `"node_online": true` và `"online": true`.

**Lỗi hay gặp**
- `poll error: ... Connection to <ip> timed out`: sai `HUB_URL` hoặc hub chưa lên mạng (xem mục 4.3).
- Mở `https://localhost:5000` báo chứng chỉ: dùng `http://localhost:5000` (cổng HTTP phụ ở mục 2.2).
- Cổng HTTPS đôi khi treo khi có kết nối rảnh; ưu tiên dùng `http://127.0.0.1:5000` cho các script.
- Muốn dừng gateway: đóng cửa sổ terminal (Ctrl-C đôi khi bị bỏ qua).

---

## 4. Phần B — Phần cứng và firmware hub

Chỉ cần làm khi hub chưa có firmware đúng, hoặc phải đổi mạng Wi-Fi (vì mật khẩu Wi-Fi nằm trong firmware).

### 4.1 Nối dây (đã kiểm thử)

Chi tiết và ảnh: `docs/evidence/hardware/pin_table.md`, `wiring_block_diagram.png`.

| Thiết bị | Chân | Ghi chú |
|---|---|---|
| Quạt | GPIO10 (cổng D8-D7), mức kích HIGH | |
| Đèn LED dây NeoPixel (4 bóng) | GPIO18 (cổng D10-D9) | độ sáng đặt ở `LIGHT_BRIGHTNESS` |
| Mic INMP441 | SCK 7, WS 8, SD 9 | cấp 3V3, nối dây chắc chắn |
| Node: DHT20 | I2C1 của node | |
| LED trạng thái | GPIO45 (NeoPixel trên board) | |

**Hai điều đã học được về mic INMP441 (ảnh hưởng độ chính xác giọng nói):**
1. Dây mic lỏng khiến mic trả về toàn số 0. Firmware có bảo vệ: nếu `rms < 5` thì ghi `NO SIGNAL: check the INMP441 wiring` và không nhận dạng. Cứ 4 giây hub in `[MIC] rms=.. peak=..`; khi yên tĩnh `rms` phải khoảng 100–200.
2. **Đèn LED dây đang bật làm nhiễu mic** (rms lên 300–1700). Hiện `LIGHT_BRIGHTNESS` đang là **10** (giá trị thử nghiệm ghi chú `TEST 2026-12-12` trong `pins.h`), ở mức này nhiễu gần bằng mức nền. Muốn đèn sáng hơn thì tăng `LIGHT_BRIGHTNESS`, đổi lại độ chính xác giọng nói giảm. Có thể tách nguồn/dây cho đèn hoặc dùng breadboard riêng để giảm nhiễu.

### 4.2 Nạp firmware hub

```powershell
cd IOT_Ass\firmware\hub
pio run -e hub -j 3 -t upload --upload-port COM5
pio run -e hub -t uploadfs --upload-port COM5      # trang web của hub (data/index.html), chỉ cần lần đầu hoặc khi sửa trang
```

(`pio` có thể ở `%USERPROFILE%\.platformio\penv\Scripts\pio.exe` nếu chưa nằm trong PATH.)

**Kết quả đúng:** cuối log `[SUCCESS]`. Build lần đầu mất vài phút (tải thư viện); lần sau khoảng 1 phút.

**Lỗi hay gặp**
- `No serial data received`: giữ nút **BOOT**, bấm **RESET** rồi thả BOOT để vào chế độ nạp, chạy lại lệnh.
- Sau khi nạp mà board không chạy: rút cắm lại cáp USB.
- Mở cổng COM bằng chương trình khác (serial monitor, script test) sẽ làm lệnh nạp thất bại; đóng chúng trước. Mở cổng COM5 bằng pyserial có thể làm board reset, đó là bình thường.

### 4.3 Xem log hub

```powershell
cd IOT_Ass\tools
.venv\Scripts\python.exe -c "import serial; s=serial.Serial('COM5',115200,timeout=1); [print(s.readline().decode(errors='ignore').rstrip()) for _ in range(200)]"
```

Các dòng cần biết:
- `[WIFI] connecting to <ssid>` rồi có IP: đã vào mạng. `[WIFI] disconnected, reconnecting` lặp mãi: sai mật khẩu, mạng không phải 2.4 GHz, hoặc ngoài vùng phủ sóng.
- `[MQTT] shared: thr=29.0 hyst=1.0 autoFan=0 kws=0.65`: đã lấy các thuộc tính chia sẻ từ CoreIOT (kws = ngưỡng giọng nói).
- `[MIC] rms=.. peak=..`: mức âm của mic, 4 giây một lần.
- `[KWS] label=bat_den conf=0.91`: kết quả nhận dạng; `[ACT] device=light on=1 src=voice`: lệnh đã thi hành.

### 4.4 Node (cảm biến)

Chỉ cần khi nạp lại node. Sửa `HUB_MAC` trong `firmware/node/src/main.cpp` thành MAC của hub (xem `http://<IP hub>/api/info`, trường `mac`), rồi:

```powershell
cd IOT_Ass\firmware\node
pio run -e node -t upload --upload-port COM6
```

Node tự dò kênh Wi-Fi để tìm hub (`[NOW] hub found on channel N`).

---

## 5. Phần C — Giọng nói trên thiết bị (TinyML)

### 5.1 Tổng quan

- Model: Edge Impulse project `smarthome_voice` (id 1190604), đặc trưng MFCC, 6 nhãn: `bat_den`, `bat_quat`, `tat_den`, `tat_quat`, `noise`, `unknown`. Thư viện Arduino nằm ở `firmware/hub/lib/smarthome_voice` (đã train với dữ liệu gốc + 2 lượt tăng cường dữ liệu).
- Hub nghe liên tục: giữ 1 giây âm thanh gần nhất, phân loại mỗi 250 ms, in `[KWS] label=.. conf=..`.
- **Quy tắc quyết định** (`firmware/hub/src/kws.cpp`, `actuators.cpp`):
  - Ngưỡng cơ bản `kwsThreshold` = **0.65** (mặc định trong `state.h`; giá trị thuộc tính chia sẻ `kwsThreshold` trên CoreIOT **ghi đè** khi hub kết nối MQTT).
  - `tat_quat` được hạ ngưỡng thêm 0.15 (thực tế 0.50) vì điểm tin cậy của nhãn này thấp hơn.
  - Một cửa sổ có điểm **≥ 0.80** thì thi hành ngay; còn lại cần **2 cửa sổ liên tiếp cùng nhãn** đạt ngưỡng.
  - Sau mỗi lệnh có thời gian chờ 1.5 giây (`KWS_COOLDOWN_MS`).
  - Âm thanh từ **mic laptop/điện thoại qua gateway** là một cửa sổ 1 giây do người dùng chủ động bấm, nên được hạ ngưỡng thêm 0.15 (`web.cpp`, `kwsOnResult(label, conf, 0.15f)`).
- Muốn đổi ngưỡng không cần nạp lại: sửa thuộc tính chia sẻ `kwsThreshold` của thiết bị `smarthome-hub` trên CoreIOT (widget "Voice confidence threshold" trên dashboard, mục Automation settings).

### 5.2 Kết quả đã đo (mọi số liệu thô ở `docs/evidence/measurements/`)

| Thử nghiệm | Kết quả | File |
|---|---|---|
| Model ban đầu, mic hub, 20 lệnh | 6/20 (30 %), 5 lần kích nhầm trong 20 s | `voice_test_20261212_005605.*` (các lần 0/20, 1/20 là thử gain khác hoặc mic hỏng: `_005229`, `_012343`, `_023246`) |
| Model mới (tăng cường dữ liệu), mic hub, ngưỡng 0.65 | 19/20 và 17/20 (85–95 %) lúc mic chưa nhiễu | `voice_test_20261212_083140.*` (19/20), `_084400.*` (17/20); thử ngưỡng 0.7: `_133213.*` (15/20) |
| Cấu hình cuối (0.65, tat_quat 0.50, 1 cửa sổ ≥ 0.8 hoặc 2 liên tiếp), mic hub, 32 lệnh | **27/32 (84 %)**: bật đèn 7/8, tắt đèn 5/8, bật quạt 8/8, tắt quạt 7/8; 3 lần kích nhầm trong 20 s nói chuyện | `voice_test_20261212_151329.*` (sau khi nối lại mic: `_143844` 12/20, `_145820` 14/20, `_150826` 17/32 khi thử ngưỡng riêng từng nhãn) |
| Tập test của Edge Impulse (67 clip thật) | lệnh 31/37 (84 %) | `ei_train.py results` |
| Mic laptop qua gateway, chưa hạ ngưỡng bấm-nói (AGC trình duyệt bật) | 8/20 (40 %); các lần trước đó 7–9/20 | `phone_mic_20261212_152222.*` (và `_134626`, `_135234`, `_140938`, `_151839`) |
| Mic laptop qua gateway, ngưỡng bấm-nói hạ 0.15 | **15/20 (75 %)**, không nhầm lệnh | `phone_mic_20261212_152939.*` |
| Mic điện thoại qua gateway (máy khác, hub gần người nói) | **33/40 (82.5 %)** đúng nhãn; hub chấp nhận 21/40 | `phone_mic_20261212_182650.*`, `_183114.*`, `phone_mic_report_20261212.md` |
| Điện thoại | **Chưa đo** (mục 6.4) | |

Hạn chế đã biết: 3 lần kích nhầm trong 20 giây nói chuyện liên tục (hub nghe tiếng nói bình thường); mẫu nhỏ (20–32 lệnh, một người nói); nhận dạng "bật điện / tắt điện" thành "bật đèn / tắt đèn" là chấp nhận được; model coi im lặng tuyệt đối (toàn số 0) là `bat_den` (đã có bảo vệ ở firmware).

---

## 6. Phần D — Các bài test

Tất cả script nằm ở `IOT_Ass/tools/`, chạy bằng `tools\.venv\Scripts\python.exe` và ghi kết quả vào `docs/evidence/measurements/`.

### 6.1 Test giọng nói trên mic của hub (`voice_test.py`)

Đứng cách hub 30–40 cm, phòng yên tĩnh. **Đóng mọi serial monitor.**

```powershell
cd IOT_Ass\tools
.venv\Scripts\python.exe voice_test.py COM5 8
```

Script đợi 5 giây rồi báo `SAY: <lệnh>` từng lượt (mỗi lệnh 3.5 s), sau đó 20 giây "nói chuyện tự do" để đếm số lần kích nhầm. Kết quả: `ok` (đúng thiết bị + trạng thái), `wrong` (thi hành lệnh khác), `none` (không có gì). Ghi `voice_test_<time>.csv/.txt` và `_windows.json`.
Nói bình thường (không hét, không thì thầm); đọc theo hướng dẫn trên màn hình.

### 6.2 Test tự động bằng loa (`loop_test.py`) và phân tích quy tắc (`sweep_rule.py`)

```powershell
.venv\Scripts\python.exe loop_test.py COM5 --peak 14000 --reps 1
.venv\Scripts\python.exe sweep_rule.py
```

`loop_test.py` phát các clip test thật qua loa PC để hub nghe bằng mic của nó (không cần người). Kết quả bi quan hơn người nói thật vì có thêm kênh loa + phòng (đã đo 9/37). `sweep_rule.py` chạy lại offline quy tắc ngưỡng × số cửa sổ liên tiếp trên điểm số đã lưu để chọn cấu hình. Cần `tools/audio/dataset/_upload/test/*.wav` (nằm trong gói dataset).

### 6.3 Test mic laptop qua gateway (`phone_mic_test.py`)

Gateway phải đang chạy (mục 3.3).

```powershell
.venv\Scripts\python.exe phone_mic_test.py 5
```

Mở `http://localhost:5000` trong Chrome và cho phép mic. Mỗi lần nghe tiếng bíp: nhìn lệnh trên terminal (`SAY: ...`), bấm nút mic trên trang và đọc lệnh. Mỗi lượt chờ tối đa 12 giây. Kết quả: `ok`, `low_conf` (nghe đúng nhưng dưới ngưỡng), `wrong`, `other` (nghe thành noise/unknown), `none`. Đặt máy host cách hub vài mét để mic hub không tự nghe lệnh (thời gian chờ 1.5 s sẽ làm từ chối kết quả).

### 6.4 Test mic điện thoại

**Cách A (nên dùng khi tường lửa không cho điện thoại vào):** ghi âm bằng app ghi âm của điện thoại.

1. In thứ tự đọc: `.venv\Scripts\python.exe phone_file_test.py order` (20 lệnh, trộn cố định).
2. Điện thoại: bật ghi âm, đọc 20 lệnh theo thứ tự, cách nhau khoảng 3 giây, nói bình thường, cách mic 30–40 cm.
3. Chuyển file (m4a/mp3/wav/ogg) sang máy host.
4. Gateway đang chạy với `VOICE_ON_HUB=1`, rồi:
   `.venv\Scripts\python.exe phone_file_test.py run "đường\dẫn\file.m4a"`
   Script cắt theo các quãng im lặng (≥ 1 s), gửi từng lệnh vào `/api/voice_audio` y hệt trình duyệt, và so sánh với thứ tự. Nếu số lệnh tìm được ≠ 20 thì script cảnh báo; ghi âm lại.

**Cách B:** mở trang gateway trên điện thoại: điện thoại cùng Wi-Fi, mạng host là **Private**, vào `https://<IP máy host>:5000`, chấp nhận chứng chỉ, bấm mic. Rồi chạy `phone_mic_test.py` trên máy host (dùng chung nhật ký giọng nói `/api/voice_log`).

Trạng thái: **cả hai cách chưa có số liệu điện thoại**. Công cụ cách A đã viết nhưng chưa chạy trên file thật.

### 6.5 Các test khác

| Việc | Lệnh | Ghi chú |
|---|---|---|
| Ghi log từng cửa sổ của model | `kws_debug_capture.py COM5` | nói theo gợi ý; ghi `kws_debug_*.log` |
| Độ trễ cục bộ (M-04..M-14) | `measure_local.py --hub http://<ip> --gateway http://127.0.0.1:5000 -n 30` | bật/tắt đèn nhiều lần |
| Độ ổn định (M-12, M-13) | `measure_stability.py cycles --hub http://<ip> -n 20` hoặc `soak --minutes 120` | |
| Gửi clip test qua gateway (số hoá) | `phone_path_test.py [peak]` | dùng clip test thật, không cần mic |
| Test đơn vị gateway | `cd gateway; .venv\Scripts\python.exe -m pytest` | cài thêm `pytest` |
| Test đơn vị công cụ âm thanh | `cd tools; .venv\Scripts\python.exe -m pytest audio mqtt` | cài thêm `pytest` |

---

## 7. Phần E — Huấn luyện lại model (tuỳ chọn)

Cần: gói dataset, khóa Edge Impulse (mục 2.3). Quy trình đã dùng:

```powershell
cd IOT_Ass\tools\audio
..\.venv\Scripts\python.exe augment.py 4          # lượt tăng cường 1 -> dataset\_upload_aug\train
..\.venv\Scripts\python.exe augment_v2.py 6       # lượt 2 (to nhỏ, dịch thời gian, cắt từ, nhiễu) -> dataset\_upload_aug2\train
..\.venv\Scripts\python.exe upload_edge_impulse.py aug2   # tải lên Edge Impulse (thêm "aug" cho lượt 1)
..\.venv\Scripts\python.exe ei_train.py features
..\.venv\Scripts\python.exe ei_train.py train
..\.venv\Scripts\python.exe ei_train.py results      # độ chính xác + ma trận nhầm lẫn
..\.venv\Scripts\python.exe ei_train.py build        # tạo smarthome_voice_v1.zip
```

Giải nén zip thư viện Arduino vào `firmware/hub/lib/smarthome_voice` (thay thư mục cũ; sao lưu bản cũ trước), rồi nạp lại hub (mục 4.2). **Tập test (`dataset/_upload/test`) là clip thật và không bao giờ được dùng để huấn luyện hay tăng cường** — giữ nguyên để số đo trung thực. Thu thêm dữ liệu: `collect.py` (từ mic hub, cần nạp `env:capture`) hoặc `import_phone.py` (từ ghi âm điện thoại); xem `tools/audio/README.md`.

---

## 8. Phần F — CoreIOT và OTA

- Thiết lập thiết bị, dashboard, rule chain, thông báo, OTA: `coreiot/README.md`. File cấu hình xuất sẵn: `coreiot/dashboard_smart_home.json`, `coreiot/rule_chain_smarthome.json` (import trong CoreIOT).
- Thiết bị cần có: `smarthome-hub`, `smarthome-gateway`; thuộc tính chia sẻ của hub: `tempThreshold=30`, `tempHysteresis=2`, `autoFan=true`, `kwsThreshold=0.65`.
- OTA: tăng `FW_VERSION` trong `firmware/hub/include/pins.h`, build `pio run -e hub`, tải `.pio/build/hub/firmware.bin` lên kho OTA của CoreIOT (title `smarthome-hub`, version trùng `FW_VERSION`) và gán cho thiết bị. Số liệu 3 lần OTA: `docs/evidence/T14/ota_runs.md`.

---

## 9. Xử lý sự cố nhanh

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| Hub không lên mạng, log `disconnected, reconnecting` | Wi-Fi 5 GHz, sai mật khẩu, xa router, hoặc đổi nơi | Chờ 45 s rồi dùng mạng `SmartHome-Hub-Setup` (mục "Đổi Wi-Fi cho hub"); hoặc bật 2.4 GHz và nạp lại bằng START_HERE.bat → 2 |
| Gateway `Connection ... timed out` | Sai IP trong `HUB_URL`, hub đổi IP | Tìm IP mới (mục 3.2), sửa `.env`, chạy lại gateway |
| Điện thoại không mở được trang | Mạng host là Public, quy tắc chặn Python | Mục 3.1; hoặc dùng mục 6.4 cách A |
| Đèn tự bật khi yên tĩnh | Mic trả về số 0 (dây lỏng) | Nối lại dây mic; xem `[MIC] rms=` |
| Giọng nói nhận kém khi đèn sáng | LED làm nhiễu mic | Giảm `LIGHT_BRIGHTNESS`, tách dây |
| `none` cả loạt khi test mic laptop | Không bấm nút mic, hoặc chưa cho phép mic | Cho phép mic trong Chrome, bấm sau mỗi tiếng bíp |
| Nạp firmware báo `No serial data received` | Board không ở chế độ nạp | Giữ BOOT + bấm RESET |
| `ModuleNotFoundError: serial/numpy` | Chạy sai Python | Dùng `tools\.venv\Scripts\python.exe` |

---

## 10. Việc còn dở (để người tiếp quản biết)

- Đo mic điện thoại (mục 6.4) rồi cập nhật dòng M-07 và mục 3.5 của `docs/report_draft.md` (các phần giọng nói của báo cáo đã được điền theo số liệu hiện có; các mục TODO còn lại là thông tin nhóm, link repo/video, ảnh bằng chứng, M-01..M-03, M-06, M-09, M-12, phụ lục A–C).
- Số đo chính thức M-07 (4 lệnh × 20 lần, mục tiêu ≥ 90 % ở 1 m), M-08 (10 phút nghe nền, ≤ 1 lần kích nhầm), M-09 (độ trễ < 1.5 s): hiện mới có các số trong mục 5.2 (mẫu nhỏ, một người nói, chưa đạt 90 %).
- `LIGHT_BRIGHTNESS = 10` là giá trị thử nghiệm: chọn mức chấp nhận được.
- Cấu hình Wi-Fi trong firmware đã nạp lên hub của chủ dự án có thể là điểm phát Wi-Fi của điện thoại; đổi lại về mạng thường dùng phải sửa `secrets.h` và nạp lại.
- README gốc (`README.md`) mô tả một số mục giọng nói theo trạng thái cũ (model mô phỏng); mục 5 của tài liệu này mới là đúng.

---

## 11. Bản đồ thư mục

```
IOT_Ass/
  HANDOFF.md                     <- tài liệu này
  README.md, PLAN.md, instruction.md, iot_smarthome_implementation_guide.md
  firmware/
    common/                      protocol.h, audio_frontend.h, audio_i2s.h
    hub/                         PlatformIO: env hub / env capture
      include/pins.h, secrets.h.example
      src/                       kws.cpp (nhận dạng), actuators.cpp (ngưỡng, thiết bị), web.cpp (REST + /api/voice_pcm),
                                 cloud.cpp (MQTT, OTA), state.h, ...
      lib/smarthome_voice/       model Edge Impulse đang dùng
      data/index.html            trang web hub
    node/                        DHT20 -> ESP-NOW
  gateway/                       gateway.py, requirements.txt, .env.example, test_gateway.py
  tools/
    voice_test.py, loop_test.py, sweep_rule.py, kws_debug_capture.py
    phone_mic_test.py, phone_path_test.py, phone_file_test.py
    measure_local.py, measure_stability.py, mqtt/fake_hub.py
    audio/                       collect.py, import_phone.py, augment*.py, upload_edge_impulse.py, ei_train.py
  coreiot/                       README + dashboard/rule chain JSON
  docs/                          report_draft.md, hub-api.md, work_allocation.md, evidence/ (ảnh, log, measurements)
```
