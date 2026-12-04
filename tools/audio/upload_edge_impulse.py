"""Upload the staged voice clips to Edge Impulse through the Ingestion API.

  python upload_edge_impulse.py            # uploads dataset/_upload/train (Training) and dataset/_upload/test (Testing)

The API key comes from tools/audio/.env (EI_API_KEY=...), a git-ignored file; it is never printed.
The label of each clip is the text before the first dot of its file name (bat_den.spk1.s1.001.wav -> bat_den).
"""
import os
import sys
from pathlib import Path

import requests

HERE = Path(__file__).parent
BATCH = 20


def load_key():
    for line in (HERE / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("EI_API_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit("EI_API_KEY missing in tools/audio/.env")


def upload(category, folder, key):
    files = sorted(Path(folder).glob("*.wav"))
    ok = fail = 0
    for label in sorted({f.name.split(".")[0] for f in files}):
        group = [f for f in files if f.name.split(".")[0] == label]
        for i in range(0, len(group), BATCH):
            part = group[i:i + BATCH]
            handles = [open(f, "rb") for f in part]
            try:
                r = requests.post(
                    f"https://ingestion.edgeimpulse.com/api/{category}/files",
                    headers={"x-api-key": key, "x-label": label, "x-disallow-duplicates": "1"},
                    files=[("data", (f.name, h, "audio/wav")) for f, h in zip(part, handles)],
                    timeout=120)
            finally:
                for h in handles:
                    h.close()
            if r.status_code == 200:
                ok += len(part)
            else:
                fail += len(part)
                print(f"  {category} {label}: HTTP {r.status_code} {r.text[:200]}")
        print(f"{category} {label}: {len(group)} files sent")
    return ok, fail


def main():
    key = load_key()
    if "aug2" in sys.argv[1:]:       # second augmentation pass (augment_v2.py)
        ok, fail = upload("training", HERE / "dataset" / "_upload_aug2" / "train", key)
        print(f"== training (augmented v2): {ok} accepted, {fail} failed")
        return
    if "aug" in sys.argv[1:]:        # only the augmented training clips made by augment.py
        ok, fail = upload("training", HERE / "dataset" / "_upload_aug" / "train", key)
        print(f"== training (augmented): {ok} accepted, {fail} failed")
        return
    base = HERE / "dataset" / "_upload"
    for category, sub in (("training", "train"), ("testing", "test")):
        ok, fail = upload(category, base / sub, key)
        print(f"== {category}: {ok} accepted, {fail} failed")


if __name__ == "__main__":
    main()
