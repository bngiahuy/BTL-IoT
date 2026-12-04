"""Drive the Edge Impulse Studio API for the voice project (project 1190604, 'smarthome_voice').

  python ei_train.py features     # generate the MFCC features
  python ei_train.py train        # train the classifier (settings in TRAIN)
  python ei_train.py results      # print the validation / test accuracy and the confusion matrix
  python ei_train.py build        # build the int8 EON Arduino library and save it as smarthome_voice_v1.zip

The studio key comes from tools/audio/.env (EI_STUDIO_KEY=...), a git-ignored file; it is never printed.
"""
import json
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).parent
PID = 1190604
B = f"https://studio.edgeimpulse.com/v1/api/{PID}"
DSP_ID, LEARN_ID = 6, 7
TRAIN = {"mode": "visual", "trainingCycles": 100, "learningRate": 0.005, "validationSetSize": 20,
         "autoClassWeights": True, "skipEmbeddingsAndMemory": True,
         "augmentationPolicySpectrogram": {"enabled": False}}
# MFCC block. The first attempt (0 Hz low edge, 20 ms frames) failed with "mel filterbank contains all zeros";
# an MFE block was tried too and trained badly (29 % validation), so the impulse uses MFCC with these values.
DSP_CONFIG = {"num_cepstral": 13, "frame_length": 0.032, "frame_stride": 0.016, "num_filters": 32,
              "fft_length": 256, "win_size": 101, "low_frequency": 300, "high_frequency": 0,
              "pre_cof": 0.98, "pre_shift": 1}


def headers():
    env = dict(l.split("=", 1) for l in (HERE / ".env").read_text(encoding="utf-8").splitlines() if "=" in l)
    return {"x-api-key": env["EI_STUDIO_KEY"], "content-type": "application/json"}


def call(method, path, body=None, **kw):
    r = requests.request(method, B + path, headers=headers(), data=json.dumps(body) if body is not None else None,
                         timeout=120, **kw)
    j = r.json() if "json" in r.headers.get("content-type", "") else {}
    if r.status_code != 200 or not j.get("success", True):
        sys.exit(f"{method} {path}: HTTP {r.status_code} {str(j.get('error') or r.text)[:300]}")
    return j


def wait(job_id, every=10):
    last = 0
    while True:
        s = call("GET", f"/jobs/{job_id}/status")["job"]
        if s.get("finished"):
            if not s.get("finishedSuccessful"):
                sys.exit(f"job {job_id} failed")
            return
        time.sleep(every)
        last += every
        if last % 60 == 0:
            print(f"  ... job {job_id} running {last} s")


def main():
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    if step == "features":
        call("POST", f"/dsp/{DSP_ID}", {"config": DSP_CONFIG})
        j = call("POST", f"/jobs/generate-features", {"dspId": DSP_ID, "calculateFeatureImportance": False,
                                                       "skipFeatureExplorer": False})
        wait(j["id"])
        print("features done")
    elif step == "train":
        call("POST", f"/training/keras/{LEARN_ID}", TRAIN)
        j = call("POST", f"/jobs/train/keras/{LEARN_ID}", TRAIN)
        wait(j["id"], 15)
        print("training done")
    elif step == "results":
        m = call("GET", f"/training/keras/{LEARN_ID}/metadata")
        names = m["classNames"]
        for v in m["modelValidationMetrics"]:
            print(f"\n== validation ({v['type']}): accuracy {v['accuracy']:.3f}, loss {v['loss']:.3f}")
            print("true\\pred ", names)
            for n, row in zip(names, v["confusionMatrix"]):
                print(f"{n:9s}", row)
        j = call("POST", "/jobs/classify", {"variant": "float32"})
        wait(j["id"], 5)
        print("\n== test set:", [(x["variant"], round(x["accuracy"], 1)) for x in call("GET", "/classify/all/metrics")["metrics"]])
        res = call("GET", "/classify/all/result", params={"variant": "float32"})["result"]
        cm = {n: {p: 0 for p in names} for n in names}
        for x in res:
            sc = x["classifications"][0]["result"][0]
            cm[x["sample"]["label"]][max(names, key=lambda n: sc[n])] += 1
        print("true\\pred ", names)
        for n in names:
            print(f"{n:9s}", [cm[n][p] for p in names])
    elif step == "build":
        j = call("POST", "/jobs/build-ondevice-model?type=arduino",
                 {"engine": "tflite-eon", "modelType": "int8"})
        wait(j["id"], 10)
        out = HERE.parent.parent / "firmware" / "hub" / "smarthome_voice_v1.zip"
        r = requests.get(B + "/deployment/download", headers=headers(),
                         params={"type": "arduino", "modelType": "int8", "engine": "tflite-eon"}, timeout=300)
        out.write_bytes(r.content)
        print("saved", out, len(r.content), "bytes")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
