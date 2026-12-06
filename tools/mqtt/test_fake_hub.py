import fake_hub as f


def test_rpc_answers():
    assert f.answer("setFan", True) == {"fan": True}
    assert f.answer("getFan", None) is True
    assert f.answer("setLight", False) == {"light": False}
    assert f.answer("nope", None) is None


def test_telemetry_keys():
    keys = {"temperature", "humidity", "node_online", "pkt_loss_pct", "light", "fan", "last_cmd",
            "last_cmd_conf", "last_cmd_src", "wifi_rssi", "uptime_s"}
    assert set(f.telemetry(0)) == keys
