from PIL import Image, ImageDraw, ImageFont
W, H = 1700, 1000
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)
F = lambda s, b=False: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf" if b else r"C:\Windows\Fonts\arial.ttf", s)
TEAL, GRAY, DARK = (15, 118, 110), (100, 116, 139), (15, 23, 42)

def box(x0, y0, x1, y1, title, sub=None, fill=(240, 253, 250), line=TEAL):
    d.rounded_rectangle((x0, y0, x1, y1), 18, fill=fill, outline=line, width=4)
    d.text((x0 + 18, y0 + 12), title, font=F(26, True), fill=DARK)
    if sub: d.text((x0 + 18, y0 + 46), sub, font=F(18), fill=GRAY)

def part(x0, y0, x1, y1, title, sub=None):
    d.rounded_rectangle((x0, y0, x1, y1), 12, fill=(255, 251, 235), outline=(217, 119, 6), width=3)
    d.text((x0 + 14, y0 + 10), title, font=F(22, True), fill=DARK)
    if sub: d.text((x0 + 14, y0 + 40), sub, font=F(17), fill=GRAY)

def wire(p0, p1, label, color=DARK, lx=None, ly=None, dash=False):
    d.line([p0, p1], fill=color, width=4)
    mx, my = (p0[0] + p1[0]) // 2, (p0[1] + p1[1]) // 2
    t = F(18, True)
    w = d.textlength(label, font=t)
    x = lx if lx is not None else mx - w / 2
    y = ly if ly is not None else my - 28
    d.rectangle((x - 4, y - 2, x + w + 4, y + 22), fill="white")
    d.text((x, y), label, font=t, fill=color)

d.text((40, 24), "Sơ đồ khối và đấu nối tín hiệu: Smart Home (node, hub, gateway, CoreIOT)", font=F(32, True), fill=DARK)

# NODE
box(40, 110, 520, 470, "NODE", "YoloUNO ESP32-S3 · MAC 10:20:BA:06:17:00")
part(70, 330, 490, 440, "Cảm biến DHT20", "Nhiệt độ + độ ẩm, giao tiếp I2C")
wire((280, 270), (280, 330), "I2C: SDA = GPIO 11, SCL = GPIO 12", TEAL, lx=60, ly=282)
d.text((60, 190), "Đọc DHT20 mỗi 5 s", font=F(20), fill=DARK)
d.text((60, 218), "Gửi ESP-NOW tới hub", font=F(20), fill=DARK)

# HUB
box(720, 110, 1260, 730, "HUB", "YoloUNO ESP32-S3 · MAC 10:20:BA:06:58:0C")
d.text((740, 188), "Web + REST (cổng 80), MQTT, OTA, giọng nói", font=F(19), fill=DARK)
part(750, 230, 1230, 330, "Micro INMP441 (I2S)", "SCK = GPIO 7 · WS = GPIO 8 · SD = GPIO 9")
part(750, 390, 1230, 490, "Quạt", "GPIO 10 (cổng D8-D7), mức tích cực HIGH")
part(750, 550, 1230, 650, "Đèn Neopixel 4 LED", "GPIO 18 (cổng D10-D9), độ sáng 100/255")
d.text((750, 670), "LED trạng thái trên board: GPIO 45 (Neopixel)", font=F(19), fill=DARK)

# node -> hub
d.line([(520, 250), (720, 250)], fill=TEAL, width=5)
d.polygon([(720, 250), (698, 240), (698, 260)], fill=TEAL)
d.text((530, 205), "ESP-NOW", font=F(22, True), fill=TEAL)
d.text((530, 268), "2,4 GHz, cùng kênh", font=F(17), fill=GRAY)
d.text((530, 290), "Wi-Fi với hub,", font=F(17), fill=GRAY)
d.text((530, 312), "không qua router", font=F(17), fill=GRAY)

# CLOUD
box(1380, 110, 1670, 330, "CoreIOT", "app.coreiot.io", fill=(239, 246, 255), line=(37, 99, 235))
d.text((1400, 190), "Dashboard, rule chain,", font=F(18), fill=DARK)
d.text((1400, 214), "cảnh báo, OTA, RPC", font=F(18), fill=DARK)
wire((1260, 200), (1380, 200), "MQTT 1883", (37, 99, 235), ly=165)
d.text((1262, 205), "Wi-Fi", font=F(17), fill=GRAY)

# PC gateway
box(1380, 470, 1670, 690, "PC gateway", "Python Flask, cổng 5000", fill=(250, 245, 255), line=(126, 34, 206))
d.text((1400, 560), "Thiết bị con smarthome-room-1", font=F(17), fill=DARK)
d.text((1400, 586), "Giao diện http://localhost:5000", font=F(17), fill=DARK)
wire((1260, 580), (1380, 580), "HTTP", (126, 34, 206), ly=545)
d.line([(1525, 470), (1525, 330)], fill=(126, 34, 206), width=4)
d.rectangle((1440, 385, 1612, 410), fill="white")
d.text((1444, 387), "MQTT Gateway API", font=F(18, True), fill=(126, 34, 206))

# Phone
box(720, 800, 1260, 950, "Điện thoại / máy tính", "Trình duyệt cùng mạng Wi-Fi", fill=(248, 250, 252), line=GRAY)
d.line([(990, 800), (990, 730)], fill=GRAY, width=4)
d.rectangle((1000, 752, 1210, 778), fill="white")
d.text((1004, 754), "HTTP: trang web hub", font=F(18, True), fill=GRAY)

# notes
d.text((40, 540), "Ghi chú", font=F(24, True), fill=DARK)
for i, t in enumerate([
    "- Chỉ vẽ các tín hiệu có trong mã nguồn (pins.h, node/main.cpp).",
    "- Nguồn 3V3/GND và mạch điều khiển quạt không vẽ ở đây:",
    "  cần bổ sung theo đúng cách nhóm đã nối trên board.",
    "- Cảm biến chỉ gắn vào node; quạt, đèn và micro gắn vào hub.",
    "- Hub cấp nguồn bằng cáp USB, cáp dữ liệu chỉ dùng khi nạp.",
]):
    d.text((40, 580 + i * 30), t, font=F(19), fill=GRAY)

im.save(__file__.replace("make_wiring_diagram.py", "wiring_block_diagram.png"))
print("saved")
