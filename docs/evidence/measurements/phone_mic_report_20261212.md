# Báo cáo đo M-07: điều khiển bằng giọng nói qua mic điện thoại (12/12/2026)

## 1. Mục tiêu
Đo độ chính xác khi nói lệnh vào **mic điện thoại** qua trang web của gateway. Đây là điều kiện "điện thoại" của chỉ tiêu M-07 (yêu cầu nhiệm vụ N02).

## 2. Đường đi của lệnh
Người dùng bấm nút mic trên trang gateway (mở trên điện thoại) và nói trong 3 s. Sau đó, theo thứ tự:
1. Điện thoại gửi bản ghi lên gateway trên PC (`POST /api/voice_audio`, kết nối https).
2. Gateway dùng ffmpeg đổi sang 16 kHz mono và cắt ra đoạn 1 s to nhất.
3. Gateway gửi đoạn 1 s đó lên hub (`/api/voice_pcm`).
4. Model TinyML (Edge Impulse) **chạy trên hub ESP32-S3** nhận dạng lệnh và bật/tắt đèn hoặc quạt.

Quy tắc quyết định trên hub:
- Ngưỡng mặc định 0.65. Đường điện thoại/laptop hạ 0.15 (chỉ có một cửa sổ 1 s), nên ngưỡng là **0.50**; riêng `tat_quat` là **0.40**.
- Sau mỗi lệnh được chấp nhận, hub **bỏ qua mọi lệnh trong 1.5 s** để một câu nói không bị thi hành hai lần.

## 3. Điều kiện đo
| Mục | Giá trị |
|---|---|
| Ngày | 12/12/2026, lượt 1 lúc 18:26, lượt 2 lúc 18:31 |
| Firmware hub | 1.2.0 (model Edge Impulse, 6 nhãn: `bat_den`, `tat_den`, `bat_quat`, `tat_quat`, `noise`, `unknown`) |
| Điện thoại | Mở `https://<IP PC>:5000` qua Wi-Fi cùng mạng LAN với hub |
| Người nói | 1 người, phòng yên tĩnh |
| Vị trí | Người nói đứng **gần hub**, vì hub được cấp nguồn bằng cáp USB-C từ laptop |
| Số lệnh | 4 lệnh × 5 lần = 20 lệnh mỗi lượt, thứ tự ngẫu nhiên, 2 lượt |
| Công cụ | `tools/phone_mic_test.py`: phát tiếng bíp và hiện lệnh cần nói, rồi đọc kết quả của hub từ `/api/voice_log` của gateway |

Script xếp mỗi lần thử vào một loại sau:
- `ok`: đúng nhãn và được hub chấp nhận.
- `low_conf`: đúng nhãn nhưng hub không chấp nhận.
- `wrong`: nhận thành lệnh khác.
- `other`: nhận thành `noise` hoặc `unknown`.
- `none`: không có bản ghi nào tới trong 12 s.

## 4. Kết quả
| Lượt | ok | low_conf | wrong | other | none | **Model nhận đúng nhãn** (ok + low_conf) | **Được chấp nhận** (ok) |
|---|---|---|---|---|---|---|---|
| 1 (18:26) | 11 | 4 | 2 | 2 | 1 | **15/20 (75 %)** | 11/20 (55 %) |
| 2 (18:31) | 10 | 8 | 1 | 1 | 0 | **18/20 (90 %)** | 10/20 (50 %) |
| Gộp | 21 | 12 | 3 | 3 | 1 | **33/40 (82.5 %)** | 21/40 (52.5 %) |

Số lần nhận đúng nhãn của từng lệnh (gộp 2 lượt):

| Lệnh | Đúng nhãn |
|---|---|
| bật đèn (`bat_den`) | 7/10 |
| tắt đèn (`tat_den`) | 7/10 |
| bật quạt (`bat_quat`) | 9/10 |
| tắt quạt (`tat_quat`) | 10/10 |

## 5. Phân tích

**Vì sao nhiều lệnh đúng nhãn vẫn bị `low_conf`.** Người nói đứng gần hub, nên **mic INMP441 trên hub cũng nghe cùng câu lệnh**. Hub tự nhận dạng và thi hành từ mic của nó trước. Khoảng 1 s sau, bản ghi từ điện thoại mới đi qua gateway tới hub, lúc đó đang trong 1.5 s chờ, nên bị bỏ qua. Bằng chứng:
- **10/12** lần `low_conf` có độ tin cậy **trên ngưỡng 0.50**, ví dụ 0.97, 0.92, 0.91, 0.87, 0.83. Theo code firmware, một kết quả trên ngưỡng chỉ có thể bị từ chối vì thời gian chờ 1.5 s.
- Trong những lần đó đèn/quạt **vẫn đổi đúng trạng thái**, nhưng do mic hub thi hành chứ không phải điện thoại.
- Chỉ 2 lần là dưới ngưỡng thật: lượt 2, lần 8 (0.45) và lần 12 (0.50, đúng sát ngưỡng).

Vì vậy, chỉ số phản ánh chất lượng nhận dạng trên mic điện thoại là **"model nhận đúng nhãn": 75 % và 90 %**. Chỉ số "được chấp nhận" bị kéo xuống do cách bố trí thí nghiệm, không phải do model nghe sai.

**Lỗi nhận dạng thật (7/40):**
- Nhầm giữa `bat_den` và `bat_quat`: 3 lần (0.87, 0.98, 0.41). Hai lệnh cùng bắt đầu bằng "bật" và chỉ khác âm cuối.
- `tat_den` nghe thành `unknown`: 3 lần (0.79, 0.53, 0.61).
- Không có bản ghi tới hub: 1 lần, ở lần thử đầu tiên của lượt 1, nhiều khả năng do người dùng chưa kịp bấm nút mic.

## 6. Kết luận và hạn chế
- Mic điện thoại qua gateway: model nhận đúng lệnh **82.5 % (33/40)**. Lượt tốt nhất đạt **90 %**, bằng mục tiêu M-07 (≥ 90 %), nhưng tính gộp thì **chưa đạt**.
- So sánh với các đường khác: mic hub 84 % (27/32), mic laptop 75 % (15/20).
- **Hạn chế:**
  - Chỉ có 1 người nói và mẫu nhỏ (40 lệnh).
  - Người nói đứng gần hub nên mic hub "tranh" lệnh với điện thoại. Muốn đo riêng tỉ lệ chấp nhận của đường điện thoại, cần đặt hub xa người nói (dây USB-C dài hoặc phòng khác), hoặc thu sẵn file ghi âm rồi chạy `tools/phone_file_test.py`.
- **Hướng cải thiện:** thêm dữ liệu cặp `bat_den`/`bat_quat` và `tat_den` thu bằng mic điện thoại.

## 7. Tệp minh chứng
- `docs/evidence/measurements/phone_mic_20261212_182650.csv` và `.txt` (lượt 1)
- `docs/evidence/measurements/phone_mic_20261212_183114.csv` và `.txt` (lượt 2)

Mỗi dòng CSV gồm: lần thử, lệnh cần nói, kết quả, nhãn hub nghe được, độ tin cậy.
