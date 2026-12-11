"""
gateway.py - Smart-home IoT gateway (T08 + T10)

- Polls the hub over HTTP (hub web server, T07)
- Aggregates readings and bridges them to CoreIOT with the ThingsBoard Gateway MQTT API
- Relays RPC commands from CoreIOT back to the hub
- Serves a small local monitoring/control UI on :5000 (T10)

Environment (or a .env file next to this script): COREIOT_HOST, GATEWAY_TOKEN (required);
COREIOT_PORT, HUB_URL, CHILD_DEVICE_NAME (optional).
"""
import json
import sys
import os
import threading
import time
from collections import deque
from pathlib import Path

import paho.mqtt.client as mqtt
import requests
from flask import Flask, jsonify, render_template_string, request


def load_env(path):
    """Tiny .env reader: KEY=VALUE lines; real environment variables win."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"\''))


load_env(Path(__file__).with_name(".env"))

HUB_URL = os.getenv("HUB_URL", "http://smarthome-hub.local").rstrip("/")
COREIOT_HOST = os.getenv("COREIOT_HOST", "")
COREIOT_PORT = int(os.getenv("COREIOT_PORT", "1883"))
GATEWAY_TOKEN = os.getenv("GATEWAY_TOKEN", "")
CHILD_NAME = os.getenv("CHILD_DEVICE_NAME", "smarthome-room-1")
MQTT_BIND = os.getenv("MQTT_BIND_ADDRESS", "")
VOICE_ON_HUB = os.getenv("VOICE_ON_HUB") == "1"   # J4: phone audio goes to the hub's TinyML model
POLL_SEC = 5          # how often the hub is polled
PUBLISH_SEC = 60      # how often aggregated data is sent to CoreIOT

lock = threading.Lock()
history = deque(maxlen=720)   # about 1 hour of samples at 5 s
latest = {"online": False}
pending = deque(maxlen=720)   # samples since the last publish (bounded if CoreIOT is down)
voice_log = deque(maxlen=30)  # newest last: which mic heard what


def log_voice(mic, heard, result, conf=None):
    with lock:
        voice_log.append({"ts": int(time.time() * 1000), "mic": mic, "heard": heard,
                          "result": result, "conf": conf})


# ---------------------------------------------------------------- hub access
def hub_get_status():
    r = requests.get(f"{HUB_URL}/api/status", timeout=3)
    r.raise_for_status()
    return r.json()


def hub_set(device, on, src="gateway"):
    """device is 'fan' or 'light'; src ('gateway' or 'voice') shows up as the hub's last_cmd_src."""
    r = requests.post(f"{HUB_URL}/api/{device}", json={"on": to_bool(on), "src": src}, timeout=3)
    r.raise_for_status()
    return r.json()


def to_bool(v):
    # bool("false") is True, and CoreIOT widgets may send strings
    if isinstance(v, str):
        return v.strip().lower() in ("true", "1", "on")
    return bool(v)


def poll_once():
    try:
        s = hub_get_status()
        s["ts"] = int(time.time() * 1000)
        with lock:
            prev = latest.get("voice_n")
        # sensor-mic command since the last poll (hub firmware >= 1.2.0 sends voice_n)
        if prev is not None and s.get("voice_n", prev) != prev:
            log_voice("sensor", s.get("last_cmd", ""), "accepted", s.get("last_cmd_conf"))
        with lock:
            latest.clear()
            latest.update(s)
            latest["online"] = True
            history.append(s)
            pending.append(s)
    except Exception as exc:  # hub unreachable
        with lock:
            latest["online"] = False
        print("poll error:", exc)


def poll_loop():
    while True:
        poll_once()
        time.sleep(POLL_SEC)


# ------------------------------------------------------------ CoreIOT bridge
def on_connect(client, userdata, flags, reason_code, properties):
    print("CoreIOT connected:", reason_code)
    client.subscribe("v1/gateway/rpc", qos=1)
    client.publish("v1/gateway/connect", json.dumps({"device": CHILD_NAME}), qos=1)


def handle_rpc(client, raw):
    """Process one v1/gateway/rpc message, forward to the hub, publish the reply."""
    try:
        payload = json.loads(raw)
        data = payload["data"]
        method, params, rpc_id = data["method"], data.get("params"), data["id"]
    except Exception as exc:
        print("bad RPC:", exc)
        return
    ok = True
    try:
        if method in ("setFan", "setLight"):
            dev = "fan" if method == "setFan" else "light"
            params = hub_set(dev, params).get(dev, to_bool(params))
        elif method in ("getFan", "getLight"):
            with lock:
                params = bool(latest.get("fan" if method == "getFan" else "light"))
        else:
            ok = False
    except Exception as exc:
        print("RPC error:", exc)
        ok = False
    reply = {"device": payload["device"], "id": rpc_id,
             "data": {"success": ok, "value": params if ok else None}}
    client.publish("v1/gateway/rpc", json.dumps(reply), qos=1)


def on_message(client, userdata, msg):
    handle_rpc(client, msg.payload.decode())


def aggregate(batch):
    """Average/max of temperature and humidity plus the last fan/light state."""
    values = {}
    for key in ("temperature", "humidity"):
        nums = [s[key] for s in batch if isinstance(s.get(key), (int, float))]
        if nums:
            values[key + "_avg"] = round(sum(nums) / len(nums), 2)
            values[key + "_max"] = max(nums)
    values["samples"] = len(batch)
    for key in ("fan", "light"):
        if key in batch[-1]:
            values[key] = batch[-1][key]
    return values


def publish_once(client):
    with lock:
        batch = list(pending)
        pending.clear()
    if not batch:
        return
    body = {CHILD_NAME: [{"ts": int(time.time() * 1000), "values": aggregate(batch)}]}
    client.publish("v1/gateway/telemetry", json.dumps(body), qos=1)


def publish_loop(client):
    while True:
        time.sleep(PUBLISH_SEC)
        publish_once(client)


# ------------------------------------------------------------------ local UI
app = Flask(__name__)

PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0f766e">
<title>Smart Home Gateway</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
:root{--bg:#f1f5f9;--card:#fff;--text:#0f172a;--muted:#64748b;--line:#e2e8f0;--brand:#0f766e;--on:#16a34a;--off:#cbd5e1;--warn:#d97706;--bad:#dc2626}
@media(prefers-color-scheme:dark){:root{--bg:#0b1220;--card:#131c2e;--text:#e5edf9;--muted:#8da0bb;--line:#243049;--off:#3a4760}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.4 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{background:var(--brand);color:#fff;padding:14px 18px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header h1{margin:0;font-size:1.2rem;font-weight:600}
header small{opacity:.85;display:block;font-size:.78rem}
.pills{display:flex;gap:8px;flex-wrap:wrap}
.pill{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:999px;background:rgba(255,255,255,.18);font-size:.8rem;white-space:nowrap}
.dot{width:9px;height:9px;border-radius:50%;background:#94a3b8}
.dot.ok{background:#4ade80}.dot.bad{background:#f87171}
main{max-width:920px;margin:0 auto;padding:14px;display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.wide{grid-column:1/-1}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;min-width:0}
.card h2{margin:0 0 10px;font-size:.78rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.big{font-size:2.6rem;font-weight:700;line-height:1}
.big span{font-size:1.1rem;font-weight:500;color:var(--muted);margin-left:2px}
.sub{margin-top:6px;font-size:.85rem;color:var(--muted)}
.row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0}
.row+.row{border-top:1px solid var(--line)}
.row b{display:block;font-size:1.05rem}
.row small{color:var(--muted)}
.sw{position:relative;width:62px;height:34px;flex:none;border:0;border-radius:999px;background:var(--off);cursor:pointer;transition:background .2s;padding:0}
.sw::after{content:"";position:absolute;top:3px;left:3px;width:28px;height:28px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.35);transition:transform .2s}
.sw.on{background:var(--on)}
.sw.on::after{transform:translateX(28px)}
.sw.busy{opacity:.55;cursor:wait}
.sw:focus-visible,.btn:focus-visible{outline:3px solid #38bdf8;outline-offset:2px}
.btn{border:0;border-radius:12px;background:var(--brand);color:#fff;font:inherit;font-weight:600;padding:10px 16px;cursor:pointer}
.btn:disabled{opacity:.6;cursor:wait}
dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:8px 16px}
dt{color:var(--muted)}dd{margin:0;text-align:right;font-variant-numeric:tabular-nums}
.good{color:var(--on)}.warn{color:var(--warn)}.bad{color:var(--bad)}
#banner{display:none;grid-column:1/-1;background:#fef2f2;color:#991b1b;border:1px solid #fecaca;border-radius:12px;padding:10px 14px;font-size:.9rem}
#banner.show{display:block}
.chartbox{position:relative;height:240px}
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600;font-size:.78rem;text-transform:uppercase;letter-spacing:.04em}
.tablewrap{overflow-x:auto}
.empty{color:var(--muted);padding:10px 0}
footer{text-align:center;color:var(--muted);font-size:.75rem;padding:4px 0 18px}
</style></head>
<body>
<header>
  <div><h1>Smart Home Gateway</h1><small>Cầu nối giữa hub và CoreIOT · giao diện giám sát tại chỗ</small></div>
  <div class="pills">
    <span class="pill"><span class="dot" id="hubDot"></span><span id="hubText">Hub: đang kiểm tra</span></span>
    <span class="pill"><span class="dot" id="nodeDot"></span><span id="nodeText">Cảm biến: -</span></span>
  </div>
</header>
<main>
  <div id="banner">Không kết nối được tới hub. Gateway đang hiển thị số liệu cuối cùng và sẽ tự thử lại.</div>

  <section class="card"><h2>Nhiệt độ</h2><div class="big"><b id="temp">--</b><span>°C</span></div><div class="sub" id="lossText">Mất gói: -</div></section>
  <section class="card"><h2>Độ ẩm</h2><div class="big"><b id="hum">--</b><span>%</span></div><div class="sub" id="wifiText">Wi-Fi hub: -</div></section>

  <section class="card">
    <h2>Điều khiển qua gateway</h2>
    <div class="row"><div><b>Quạt</b><small id="fanText">-</small></div><button class="sw" id="fan" role="switch" aria-checked="false" aria-label="Quạt"></button></div>
    <div class="row"><div><b>Đèn</b><small id="lightText">-</small></div><button class="sw" id="light" role="switch" aria-checked="false" aria-label="Đèn"></button></div>
  </section>

  <section class="card">
    <h2>Giọng nói</h2>
    <p style="margin:0 0 10px">Micro trên hub luôn lắng nghe: chỉ cần nói gần hub.</p>
    <button class="btn" id="mic">&#127908; Nói lệnh bằng micro điện thoại</button>
    <div class="sub" id="heard">Micro điện thoại cần mở trang qua https.</div>
  </section>

  <section class="card wide">
    <h2>Nhiệt độ và độ ẩm gần đây</h2>
    <div class="chartbox"><canvas id="c"></canvas></div>
    <div class="sub" id="chartNote"></div>
  </section>

  <section class="card wide">
    <h2>Nhật ký giọng nói</h2>
    <div class="tablewrap"><table>
      <thead><tr><th>Giờ</th><th>Micro</th><th>Nghe được</th><th>Kết quả</th></tr></thead>
      <tbody id="vlog"></tbody>
    </table></div>
  </section>

  <section class="card wide">
    <h2>Hệ thống hub</h2>
    <dl>
      <dt>Phiên bản firmware</dt><dd id="fw">-</dd>
      <dt>Thời gian chạy</dt><dd id="up">-</dd>
      <dt>Cập nhật lần cuối</dt><dd id="last">-</dd>
    </dl>
  </section>
</main>
<footer>Tự làm mới mỗi 5 giây · cổng 5000</footer>
<script>
const $ = id => document.getElementById(id);
let pending = {fan:false, light:false}, fails = 0, lastOk = 0, chart = null;

function uptime(s){const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h?h+' giờ '+m+' phút':m+' phút';}
function setSw(id,on){const b=$(id);b.classList.toggle('on',on);b.setAttribute('aria-checked',on);$(id+'Text').textContent=on?'Đang bật':'Đang tắt';}
const esc = t => String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;');

if (window.Chart) {
  chart = new Chart($('c'), {type:'line',
    data:{labels:[],datasets:[
      {label:'Nhiệt độ (°C)',data:[],borderColor:'#dc2626',backgroundColor:'#dc2626',tension:.3,pointRadius:0,yAxisID:'y'},
      {label:'Độ ẩm (%)',data:[],borderColor:'#2563eb',backgroundColor:'#2563eb',tension:.3,pointRadius:0,yAxisID:'y1'}]},
    options:{maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
      scales:{y:{position:'left',title:{display:true,text:'°C'}},
              y1:{position:'right',grid:{drawOnChartArea:false},title:{display:true,text:'%'}},
              x:{ticks:{maxTicksLimit:6}}}}});
} else {
  $('chartNote').textContent = 'Không tải được thư viện biểu đồ (cần internet). Các số liệu khác vẫn hoạt động.';
}

function render(s){
  const online = !!s.online;
  $('hubDot').className = 'dot ' + (online ? 'ok' : 'bad');
  $('hubText').textContent = online ? 'Hub: trực tuyến' : 'Hub: mất kết nối';
  $('nodeDot').className = 'dot ' + (online && s.node_online ? 'ok' : 'bad');
  $('nodeText').textContent = 'Cảm biến: ' + (online && s.node_online ? 'trực tuyến' : 'mất kết nối');
  $('banner').classList.toggle('show', !online);
  if (s.temperature !== undefined) $('temp').textContent = s.temperature.toFixed(1);
  if (s.humidity !== undefined) $('hum').textContent = s.humidity.toFixed(0);
  if (s.pkt_loss_pct !== undefined) $('lossText').textContent = 'Mất gói: ' + s.pkt_loss_pct.toFixed(1) + ' %';
  if (s.wifi_rssi !== undefined) $('wifiText').textContent = 'Wi-Fi hub: ' + s.wifi_rssi + ' dBm';
  if (!pending.fan && s.fan !== undefined) setSw('fan', s.fan);
  if (!pending.light && s.light !== undefined) setSw('light', s.light);
  if (s.fw_version) $('fw').textContent = s.fw_version;
  if (s.uptime_s !== undefined) $('up').textContent = uptime(s.uptime_s);
}

async function refresh(){
  try {
    render(await (await fetch('/api/state', {cache:'no-store'})).json());
    const v = await (await fetch('/api/voice_log', {cache:'no-store'})).json();
    $('vlog').innerHTML = v.length ? v.map(x =>
      '<tr><td>' + new Date(x.ts).toLocaleTimeString() + '</td>' +
      '<td>' + (x.mic == 'phone' ? '&#128241; Điện thoại' : '&#127897; Hub') + '</td>' +
      '<td>' + esc(x.heard) + (x.conf != null ? ' (' + Math.round(x.conf*100) + ' %)' : '') + '</td>' +
      '<td>' + esc(x.result) + '</td></tr>').join('')
      : '<tr><td colspan="4" class="empty">Chưa có lệnh giọng nói nào.</td></tr>';
    if (chart) {
      const h = await (await fetch('/api/history', {cache:'no-store'})).json();
      chart.data.labels = h.map(x => new Date(x.ts).toLocaleTimeString());
      chart.data.datasets[0].data = h.map(x => x.temperature);
      chart.data.datasets[1].data = h.map(x => x.humidity);
      chart.update('none');
    }
    fails = 0; lastOk = Date.now();
  } catch (e) { if (++fails >= 2) $('banner').classList.add('show'); }
  $('last').textContent = lastOk ? Math.round((Date.now() - lastOk) / 1000) + ' giây trước' : '-';
}

async function toggle(d){
  if (pending[d]) return;
  const b = $(d), want = !b.classList.contains('on');
  pending[d] = true; b.classList.add('busy'); setSw(d, want);
  try {
    const r = await fetch('/api/control', {method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({device:d, on:want})});
    if (!r.ok) throw new Error(r.status);
  } catch (e) { setSw(d, !want); $('banner').classList.add('show'); }
  pending[d] = false; b.classList.remove('busy'); refresh();
}
$('fan').onclick = () => toggle('fan');
$('light').onclick = () => toggle('light');

// Phone voice: record 3 s with the phone mic (needs https), the gateway recognises it on the PC.
$('mic').onclick = async () => {
  const out = $('heard'), btn = $('mic');
  btn.disabled = true;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false, noiseSuppression:false, autoGainControl:true, channelCount:1}});
    const rec = new MediaRecorder(stream), parts = [];
    rec.ondataavailable = e => parts.push(e.data);
    rec.onstop = async () => {
      stream.getTracks().forEach(t => t.stop());
      out.textContent = 'Đang nhận dạng...';
      try {
        const r = await fetch('/api/voice_audio', {method:'POST', body:new Blob(parts, {type:rec.mimeType})});
        const res = await r.json();
        out.textContent = '"' + (res.heard || '') + '" → ' + (res.error || (res.device + ' ' + (res.on ? 'BẬT' : 'TẮT')));
      } catch (e) { out.textContent = 'Lỗi gửi âm thanh: ' + e.message; }
      btn.disabled = false; refresh();
    };
    rec.start(); out.textContent = 'Đang nghe... (3 giây)';
    setTimeout(() => rec.stop(), 3000);
  } catch (e) { out.textContent = 'Lỗi micro: ' + e.message + ' (mở trang qua https)'; btn.disabled = false; }
};

refresh(); setInterval(() => { if (!document.hidden) refresh(); }, 5000);
</script></body></html>"""


@app.route("/")
def index():
    return render_template_string(PAGE)


@app.route("/api/state")
def api_state():
    with lock:
        return jsonify(latest)


@app.route("/api/voice_log")
def api_voice_log():
    with lock:
        return jsonify(list(voice_log)[::-1])


@app.route("/api/history")
def api_history():
    with lock:
        return jsonify(list(history)[-120:])


@app.route("/api/control", methods=["POST"])
def api_control():
    body = request.get_json(force=True, silent=True) or {}
    device = body.get("device")
    if device not in ("fan", "light"):
        return jsonify({"error": "unknown device"}), 400
    try:
        result = hub_set(device, body.get("on"))
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502
    # Update the cached state now: the next poll is up to POLL_SEC away and the page would otherwise
    # read the old value back and flip its switch.
    if isinstance(result.get(device), bool):
        with lock:
            latest[device] = result[device]
    return jsonify(result)


def parse_voice(text):
    """'bật đèn' -> ('light', True); None when the words are missing or ambiguous."""
    t = " " + text.lower() + " "
    on, off = any(w in t for w in ("bật", "mở")), "tắt" in t
    devices = [d for d, w in (("light", "đèn"), ("fan", "quạt")) if w in t]
    if on == off or len(devices) != 1:
        return None
    return devices[0], on


def run_voice(texts, mic="phone"):
    """Act on the first recognised alternative that is a command; return (json, status)."""
    for text in texts:
        cmd = parse_voice(str(text))
        if cmd:
            try:
                hub_set(*cmd, src="voice")
            except Exception as exc:
                log_voice(mic, text, f"hub error: {exc}")
                return {"heard": text, "error": str(exc)}, 502
            log_voice(mic, text, f"{cmd[0]} {'ON' if cmd[1] else 'OFF'}")
            return {"heard": text, "device": cmd[0], "on": cmd[1]}, 200
    heard = texts[0] if texts else ""
    log_voice(mic, heard, "no command recognised")
    return {"heard": heard, "error": "no command recognised"}, 422


def recognise(pcm):
    """16 kHz mono s16le PCM -> Vietnamese alternatives, best first (Google STT, needs internet)."""
    import speech_recognition as sr
    try:
        res = sr.Recognizer().recognize_google(sr.AudioData(pcm, 16000, 2), language="vi-VN", show_all=True)
    except sr.UnknownValueError:
        return []
    return [a["transcript"] for a in res.get("alternative", [])] if isinstance(res, dict) else []


def to_pcm16k(audio_bytes):
    """Any recording (webm/ogg/mp4, any rate) -> 16 kHz mono s16le PCM."""
    import subprocess
    import imageio_ffmpeg
    return subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", "pipe:0",
                           "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                          input=audio_bytes, capture_output=True, check=True).stdout


def transcribe(audio_bytes):
    """Phone recording -> Vietnamese alternatives (Google STT stand-in)."""
    return recognise(to_pcm16k(audio_bytes))


def loudest_second(pcm):
    """1 s centred on the loudest 20 ms, like tools/audio/collect.py crop_peak (the model's training clips)."""
    import array
    s, n, chunk = array.array("h", pcm), 16000, 320
    if len(s) <= n:
        return pcm
    best = max(range(0, len(s) - chunk + 1, chunk), key=lambda i: sum(v * v for v in s[i:i + chunk]))
    begin = min(max(best + chunk // 2 - n // 2, 0), len(s) - n)
    return s[begin:begin + n].tobytes()


LABEL_CMD = {"bat_den": ("light", True), "tat_den": ("light", False),
             "bat_quat": ("fan", True), "tat_quat": ("fan", False)}


def hub_classify(pcm):
    """Run 1 s of phone audio through the hub's model; the hub acts on it itself."""
    r = requests.post(f"{HUB_URL}/api/voice_pcm",
                      files={"audio": ("clip.pcm", pcm, "application/octet-stream")}, timeout=10)
    r.raise_for_status()
    return r.json()


def normalise_level(pcm, target_peak=8000):
    """Scale to the level the hub mic gives for normal speech at 20-30 cm (peak 6000-9000), the level the model was
    trained and tuned on. Near-silence (peak < 400) is left alone so room noise is not amplified into a 'word'."""
    import array
    a = array.array("h", pcm)
    peak = max((abs(v) for v in a), default=0)
    print(f"phone clip peak={peak}")
    if peak < 400:
        return pcm
    k = target_peak / peak
    return array.array("h", (max(-32768, min(32767, int(v * k))) for v in a)).tobytes()


def phone_on_hub(audio_bytes):
    """J4 phone path: returns (json, status) for the page, logs a phone row."""
    res = hub_classify(normalise_level(loudest_second(to_pcm16k(audio_bytes))))
    with lock:  # the hub's voice_n went up: stop the poller logging this as a sensor-mic row
        latest["voice_n"] = res.get("voice_n", latest.get("voice_n"))
    label, conf, ok = res.get("label", ""), res.get("conf"), res.get("accepted")
    cmd = LABEL_CMD.get(label)
    result = f"{cmd[0]} {'ON' if cmd[1] else 'OFF'}" if ok and cmd else "rejected"
    log_voice("phone", label, result, conf)
    if ok and cmd:
        return {"heard": label, "conf": conf, "device": cmd[0], "on": cmd[1]}, 200
    return {"heard": label, "conf": conf, "error": f"rejected ({label} {conf:.2f})"}, 422


def hub_utterance():
    """MIC_STT: next 2 s clip the hub caught (16 kHz s16le), or None."""
    r = requests.get(f"{HUB_URL}/api/utterance", timeout=5)
    r.raise_for_status()
    return r.content if r.status_code == 200 and r.content else None


def hub_voice_once():
    """MIC_STT: recognise one hub clip; sounds without words are not logged."""
    pcm = hub_utterance()
    if pcm is None:
        return False
    import array, wave
    a = array.array("h", pcm)
    with wave.open("last_hub_clip.wav", "wb") as w:  # MIC_STT debug: listen to what the hub caught
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(pcm)
    texts = recognise(pcm)
    print(f"hub clip peak={max(map(abs, a))} -> {texts}")
    if texts:
        run_voice(texts, mic="sensor")
    return True


def hub_voice_loop():
    while True:
        try:
            if not hub_voice_once():
                time.sleep(0.3)
        except Exception as exc:
            print("hub mic error:", exc)
            time.sleep(2)


@app.route("/api/voice", methods=["POST"])
def api_voice():
    """Text already recognised elsewhere: {"texts": [...]} or {"text": "..."}."""
    body = request.get_json(force=True, silent=True) or {}
    out, code = run_voice(body.get("texts") or [body.get("text", "")])
    return jsonify(out), code


@app.route("/api/voice_audio", methods=["POST"])
def api_voice_audio():
    """Raw audio recorded by the phone page; recognised on the PC."""
    if not request.data:
        return jsonify({"error": "no audio"}), 400
    if VOICE_ON_HUB:
        try:
            out, code = phone_on_hub(request.data)
        except Exception as exc:
            return jsonify({"error": f"hub model failed: {exc}"}), 502
        return jsonify(out), code
    try:
        texts = transcribe(request.data)
    except Exception as exc:
        return jsonify({"error": f"recognition failed: {exc}"}), 502
    out, code = run_voice(texts)
    return jsonify(out), code


# ---------------------------------------------------------------------- main
def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Vietnamese text in prints on a Windows console
    if not (COREIOT_HOST and GATEWAY_TOKEN):
        raise SystemExit("Set COREIOT_HOST and GATEWAY_TOKEN (see .env.example)")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="smarthome-gateway")
    client.username_pw_set(GATEWAY_TOKEN)
    client.on_connect = on_connect
    client.on_message = on_message
    # MQTT_BIND_ADDRESS: local IP of the network card to use (a PC on two networks may have its default route
    # on a network that resets MQTT connections); empty = let the OS choose.
    client.connect_async(COREIOT_HOST, COREIOT_PORT, keepalive=60, bind_address=MQTT_BIND)  # retries in background
    client.loop_start()
    threading.Thread(target=poll_loop, daemon=True).start()
    if not VOICE_ON_HUB:  # with the model the hub mic is handled on the hub itself
        threading.Thread(target=hub_voice_loop, daemon=True).start()   # MIC_STT
    threading.Thread(target=publish_loop, args=(client,), daemon=True).start()
    # Phones only allow the microphone on https pages: GATEWAY_HTTPS=1 serves a self-signed certificate.
    https = os.getenv("GATEWAY_HTTPS") == "1"
    local_port = os.getenv("GATEWAY_LOCAL_HTTP_PORT")   # e.g. 5001: plain http://localhost:5001 for this PC's own browser
    if https and local_port:                           # (localhost may use the mic over http; the phone uses https on 5000)
        threading.Thread(target=lambda: app.run(host="127.0.0.1", port=int(local_port)), daemon=True).start()
    app.run(host="0.0.0.0", port=5000, ssl_context="adhoc" if https else None)


if __name__ == "__main__":
    main()
