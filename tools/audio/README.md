# Audio dataset tools (guide 7.11)

    pip install -r ../requirements.txt
    python collect.py --port COM5 --monitor                       # level meter, pick gain
    python collect.py --port COM5 --speaker an --session s1 --auto 40 --count 200 --labels bat_den
    python collect.py --port COM5 --speaker an --session s1 --auto 60 --count 200 --labels noise unknown

Flash `env:capture` first and close any serial monitor. Output: `dataset/<label>/<label>.<speaker>.<session>.<nnn>.wav`
(16 kHz mono 16-bit). Frame format and tuning: guide 7.11.5-7.11.6. Self-test: `pytest` in this folder.

## Phone / PC recordings

Record one take per label on any phone app (m4a, mp3, wav ...), same rules as the hub mic: a command every ~2 s
with pauses; `noise` / `unknown` as continuous sound. Copy the files to the PC, then:

    python import_phone.py --label bat_den --speaker spk1 --session p1 take1.m4a take2.m4a

Clips are cut by the same code as `collect.py` and saved in the same format and folder. Use session names
starting with `p` for phone clips. The model runs on the hub mic, so keep the **test set hub-mic only**,
and record a good share of the training data on the hub mic as well.
