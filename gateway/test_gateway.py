import json

import pytest

import gateway as g

REAL_HUB_SET = g.hub_set  # the autouse fixture replaces it


class FakeClient:
    def __init__(self):
        self.sent = []

    def publish(self, topic, payload, qos=0):
        self.sent.append((topic, json.loads(payload)))


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    g.latest.clear(); g.latest["online"] = False
    g.history.clear(); g.pending.clear(); g.voice_log.clear()
    calls = []
    monkeypatch.setattr(g, "hub_set", lambda d, on, src="gateway": calls.append((d, on)) or {d: g.to_bool(on)})
    return calls


def rpc(method, params=None, i=7):
    return json.dumps({"device": "smarthome-room-1", "data": {"id": i, "method": method, "params": params}})


def test_rpc_set_fan_forwards_and_replies(clean):
    c = FakeClient()
    g.handle_rpc(c, rpc("setFan", True))
    assert clean == [("fan", True)]
    assert c.sent == [("v1/gateway/rpc", {"device": "smarthome-room-1", "id": 7,
                                          "data": {"success": True, "value": True}})]


def test_rpc_set_light_string_param(clean):
    c = FakeClient()
    g.handle_rpc(c, rpc("setLight", "false"))
    assert clean == [("light", "false")]
    assert c.sent[0][1]["data"]["value"] is False


def test_rpc_get_uses_latest():
    g.latest.update(fan=True, light=False)
    c = FakeClient()
    g.handle_rpc(c, rpc("getFan"))
    g.handle_rpc(c, rpc("getLight"))
    assert [m[1]["data"]["value"] for m in c.sent] == [True, False]


def test_rpc_unknown_and_hub_error(monkeypatch):
    c = FakeClient()
    g.handle_rpc(c, rpc("reboot"))
    assert c.sent[0][1]["data"]["success"] is False

    def boom(d, on):
        raise RuntimeError("hub down")
    monkeypatch.setattr(g, "hub_set", boom)
    g.handle_rpc(c, rpc("setFan", True, i=8))
    assert c.sent[1][1]["id"] == 8 and c.sent[1][1]["data"]["success"] is False


def test_rpc_garbage_is_ignored():
    c = FakeClient()
    g.handle_rpc(c, "not json")
    assert c.sent == []


def test_aggregate_and_publish():
    g.pending.extend([
        {"temperature": 20, "humidity": 50, "fan": False, "light": False},
        {"temperature": 30, "humidity": 70, "fan": True, "light": False},
        {"temperature": None, "humidity": 60, "fan": True, "light": True},
    ])
    c = FakeClient()
    g.publish_once(c)
    topic, body = c.sent[0]
    v = body["smarthome-room-1"][0]["values"]
    assert topic == "v1/gateway/telemetry"
    assert v == {"temperature_avg": 25.0, "temperature_max": 30, "humidity_avg": 60.0,
                 "humidity_max": 70, "samples": 3, "fan": True, "light": True}
    assert not g.pending
    g.publish_once(c)          # nothing pending: nothing sent
    assert len(c.sent) == 1


def test_poll_once_online_and_offline(monkeypatch):
    monkeypatch.setattr(g, "hub_get_status", lambda: {"temperature": 25, "fan": True})
    g.poll_once()
    assert g.latest["online"] is True and len(g.history) == 1 and len(g.pending) == 1

    def boom():
        raise OSError("unreachable")
    monkeypatch.setattr(g, "hub_get_status", boom)
    g.poll_once()
    assert g.latest["online"] is False


def test_ui_routes(clean):
    http = g.app.test_client()
    assert b"Smart Home Gateway" in http.get("/").data
    g.latest.update(online=True, fan=True)
    g.history.append({"ts": 1, "temperature": 25})
    assert http.get("/api/state").get_json()["fan"] is True
    assert http.get("/api/history").get_json() == [{"ts": 1, "temperature": 25}]
    r = http.post("/api/control", json={"device": "fan", "on": True})
    assert r.get_json() == {"fan": True} and clean == [("fan", True)]
    assert http.post("/api/control", json={"device": "tv", "on": True}).status_code == 400
    assert http.post("/api/control", data="junk").status_code == 400


def test_ui_control_updates_cached_state_at_once(clean):
    """The page reads /api/state right after a switch; it must not return the value from before the command."""
    http = g.app.test_client()
    g.latest.update(online=True, light=False)
    http.post("/api/control", json={"device": "light", "on": True})
    assert http.get("/api/state").get_json()["light"] is True


def test_ui_control_hub_failure(monkeypatch):
    def boom(d, on):
        raise OSError("down")
    monkeypatch.setattr(g, "hub_set", boom)
    assert g.app.test_client().post("/api/control", json={"device": "fan", "on": 1}).status_code == 502


@pytest.mark.parametrize("text,expected", [
    ("bật đèn", ("light", True)), ("Tắt đèn đi", ("light", False)),
    ("mở quạt", ("fan", True)), ("TẮT QUẠT", ("fan", False)),
    ("bật tắt đèn", None), ("bật đèn và quạt", None), ("xin chào", None), ("", None),
])
def test_parse_voice(text, expected):
    assert g.parse_voice(text) == expected


def test_voice_route_uses_first_matching_alternative(clean):
    c = g.app.test_client()
    r = c.post("/api/voice", json={"texts": ["bạc đen", "tắt đèn"]})
    assert r.status_code == 200 and r.get_json()["device"] == "light" and clean == [("light", False)]
    r = c.post("/api/voice", json={"texts": ["xin chào"]})
    assert r.status_code == 422 and clean == [("light", False)]


def test_voice_audio_route(clean, monkeypatch):
    c = g.app.test_client()
    assert c.post("/api/voice_audio", data=b"").status_code == 400
    monkeypatch.setattr(g, "transcribe", lambda b: ["bạc đen", "bật đèn"])
    r = c.post("/api/voice_audio", data=b"fake-webm")
    assert r.status_code == 200 and r.get_json()["on"] is True and clean == [("light", True)]
    monkeypatch.setattr(g, "transcribe", lambda b: (_ for _ in ()).throw(RuntimeError("offline")))
    assert c.post("/api/voice_audio", data=b"x").status_code == 502


def test_voice_log_marks_phone_and_sensor_mic(clean, monkeypatch):
    c = g.app.test_client()
    c.post("/api/voice", json={"text": "bật quạt"})
    c.post("/api/voice", json={"text": "xin chào"})
    status = {"voice_n": 0, "last_cmd": "", "light": False}
    monkeypatch.setattr(g, "hub_get_status", lambda: dict(status))
    g.poll_once()                                  # first poll: no sensor entry
    status.update(voice_n=1, last_cmd="tat_den", last_cmd_conf=0.93)
    g.poll_once()
    g.poll_once()                                  # unchanged: no duplicate
    log = c.get("/api/voice_log").get_json()       # newest first
    assert [x["mic"] for x in log] == ["sensor", "phone", "phone"]
    assert log[0]["heard"] == "tat_den" and log[0]["conf"] == 0.93
    assert log[1]["result"] == "no command recognised" and log[2]["result"] == "fan ON"


def test_hub_voice_once_logs_sensor_mic(clean, monkeypatch):
    monkeypatch.setattr(g, "hub_utterance", lambda: None)
    assert g.hub_voice_once() is False
    monkeypatch.setattr(g, "hub_utterance", lambda: bytes(64000))
    monkeypatch.setattr(g, "recognise", lambda pcm: [])          # a clap: nothing logged
    assert g.hub_voice_once() is True and not g.voice_log
    monkeypatch.setattr(g, "recognise", lambda pcm: ["tắt quạt"])
    g.hub_voice_once()
    assert clean == [("fan", False)] and g.voice_log[-1]["mic"] == "sensor"


def test_hub_set_tags_source(monkeypatch):
    sent = []
    class R:
        def raise_for_status(self): pass
        def json(self): return {"fan": True}
    monkeypatch.setattr(g.requests, "post", lambda url, json, timeout: sent.append(json) or R())
    REAL_HUB_SET("fan", "true")
    REAL_HUB_SET("light", False, src="voice")
    assert sent == [{"on": True, "src": "gateway"}, {"on": False, "src": "voice"}]


def test_loudest_second_centres_on_the_word():
    import array
    s = array.array("h", [0] * 48000)
    for i in range(30000, 30320):
        s[i] = 9000
    out = array.array("h", g.loudest_second(s.tobytes()))
    assert len(out) == 16000 and out[8000] == 9000 and g.loudest_second(bytes([1, 0]) * 10) == bytes([1, 0]) * 10


def test_phone_on_hub(clean, monkeypatch):
    monkeypatch.setattr(g, "VOICE_ON_HUB", True)
    monkeypatch.setattr(g, "to_pcm16k", lambda b: bytes(64000))
    sent = []
    reply = {"label": "bat_quat", "conf": 0.95, "accepted": True, "voice_n": 4}
    monkeypatch.setattr(g, "hub_classify", lambda pcm: sent.append(len(pcm)) or dict(reply))
    c = g.app.test_client()
    r = c.post("/api/voice_audio", data=b"webm")
    assert r.status_code == 200 and r.get_json()["device"] == "fan" and sent == [32000]
    assert g.latest["voice_n"] == 4 and g.voice_log[-1]["mic"] == "phone"
    reply.update(label="noise", accepted=False)
    r = c.post("/api/voice_audio", data=b"webm")
    assert r.status_code == 422 and g.voice_log[-1]["result"] == "rejected"
    assert clean == []  # the hub switched the fan itself; the gateway sent no command
