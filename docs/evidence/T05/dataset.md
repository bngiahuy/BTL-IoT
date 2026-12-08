# T05 - Du lieu va huan luyen (tom tat)

Project Edge Impulse: `smarthome_voice`. Model xuat vao `firmware/hub/lib/smarthome_voice/` (Arduino library, EON, int8).

## Clip that (ghi am bang mic hub va dien thoai)

| Nhan | Huan luyen | Kiem tra |
|---|---|---|
| bat_den | 90 | 8 |
| bat_quat | 87 | 15 |
| tat_den | 87 | 6 |
| tat_quat | 77 | 8 |
| noise | 90 | 15 |
| unknown | 90 | 15 |
| Tong | 521 | 67 |

- 588 clip that, 2 nguoi noi (`spk1`, `spk2`). Tap kiem tra chi co clip that cua mot nguoi noi, khong dung de huan luyen hay tang cuong.
- Tang cuong (chi tren tap huan luyen): `tools/audio/augment.py`, `augment_v2.py` (them 2 932 clip); Edge Impulse: Training 5 537 mau, Test 67 clip that, 1 h 33 m 24 s du lieu (`1_data_acquisition.png`; EI canh bao chia 99/1 vi tap test co y giu nho).
- Cong cu: `firmware/hub` env `capture`, `tools/audio/collect.py`, `import_phone.py`, `upload_edge_impulse.py`, `ei_train.py`.

## Ket qua (Edge Impulse)

- Validation (int8, mau da tang cuong): 81.2 %.
- Test 67 clip that (float32): 55.2 % tong (Studio tinh mau uncertain la sai); 4 lenh: 26/37 (70 %) theo Studio, 31/37 (84 %) theo nhan diem cao nhat. Sai so con lai la `noise` / `unknown`.
- Chi tiet do tren thiet bi: `../measurements/results.md`.

## Con thieu (nguoi lam model chup man hinh Edge Impulse, che API key)

- Data acquisition (so mau theo nhan), Create impulse (MFCC, Classification), Classifier (accuracy/loss), Model testing (confusion matrix), Deployment (RAM/flash/latency).
