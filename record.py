# 
# record sound from the microphone and save it as a WAV file.
# 
#     How to run 
#     python record.py       
#     python record.py 10 -> records 10 seconds
#     python record.py 15 throttle_low -> 15 seconds, file name ends with _throttle_low
#

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta

import sounddevice as sd
import soundfile as sf

# ---------- Settings ----------
# INMP441 over I2S (main microphone)
MIC_NAME = "googlevoicehat"   # part of the sound card name (python -m sounddevice)
SAMPLE_RATE = 48000           # the I2S card only offers 48 kHz
CHANNELS = 2                  # the I2S card always gives 2 channels; one INMP441 is on the left
# USB headset (fallback, story E1003):
# MIC_NAME = "USB Audio"; SAMPLE_RATE = 16000; CHANNELS = 1

SKIP_SECONDS = 1              # the INMP441 is noisy for the first ~1 s after it starts, so cut it off
SECONDS = 60             # default length of a recording
FOLDER = "recordings"    # where the files are saved

# The length can also be given on the command line: python record.py 10
if len(sys.argv) > 1:
    SECONDS = float(sys.argv[1])

# A label can be given after the length: python record.py 15 throttle_low
# It goes into the file name and the .json, so you know what each recording is.
# Anything that is not a letter, number, - or _ becomes _ (so the file name is always safe).
LABEL = ""
if len(sys.argv) > 2:
    LABEL = "".join(c if c.isalnum() or c in "-_" else "_" for c in sys.argv[2])


# ---------- 1. Find the microphone ----------
mic = None
for number, device in enumerate(sd.query_devices()):
    if MIC_NAME in device["name"] and device["max_input_channels"] > 0:
        mic = number
        break

if mic is None:
    print(f"Error: no microphone with '{MIC_NAME}' in its name was found.")
    print("These are the devices I can see:")
    print(sd.query_devices())
    sys.exit(1)

print("Using microphone:", sd.query_devices(mic)["name"])


# ---------- 2. Check the clock ( for the UTC time) ----------
result = subprocess.run(["timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                        capture_output=True, text=True)
clock_ok = result.stdout.strip() == "yes"
if not clock_ok:
    print("Warning: the clock is not synchronised, so the UTC time may be wrong.")


# ---------- 3. Record ----------
start_time = datetime.now(timezone.utc)
print(f"Recording {SECONDS:g} seconds...")

try:
    # sd.rec() starts recording in the background and returns straight away
    audio = sd.rec(int((SECONDS + SKIP_SECONDS) * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                   channels=CHANNELS, dtype="int32", device=mic)

    # Wait for the recording, plus 2 seconds extra.
    # If it is still running after that, the microphone stopped sending sound

    time.sleep(SECONDS + SKIP_SECONDS + 2)
    if sd.get_stream().active:
        sd.stop()
        raise RuntimeError("the microphone stopped sending sound (unplugged?)")

except Exception as error:
    # Nothing has been written to disk yet, so no empty file is left behind.
    print("Error: the recording failed:", error)
    print("No file was saved.")
    sys.exit(1)

# Check if there were any gaps in the audio.
gaps = sd.get_status().input_overflow  # "overflow" means a small gap in the audio

# Keep only the left channel (where the INMP441 is) and cut off the noisy first second.
audio = audio[int(SKIP_SECONDS * SAMPLE_RATE):, 0]
start_time = start_time + timedelta(seconds=SKIP_SECONDS)


# ---------- 4. Save the WAV file and its details ----------
os.makedirs(FOLDER, exist_ok=True)
name = start_time.strftime("%Y-%m-%dT%H-%M-%SZ")
if LABEL:
    name = name + "_" + LABEL
wav_path = f"{FOLDER}/{name}.wav"

sf.write(wav_path, audio, SAMPLE_RATE, subtype="PCM_24")   # the INMP441 gives 24-bit sound

details = {
    "file": f"{name}.wav",
    "label": LABEL,
    "start_utc": start_time.isoformat(),
    "seconds": SECONDS,
    "sample_rate": SAMPLE_RATE,
    "bits": 24,
    "channel": "left",
    "microphone": sd.query_devices(mic)["name"],
    "clock_synchronised": clock_ok,
    "gaps_in_audio": gaps,
}
with open(f"{FOLDER}/{name}.json", "w") as file:
    json.dump(details, file, indent=2)

print("Saved", wav_path)
if gaps:
    print("Warning: some audio was missed, recording has small gaps.")
