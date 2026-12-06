#
# send_to_dashboard.py - like listen.py, but sends the results to the laptop dashboard.
#
# The laptop starts this script over ssh (dashboard.py does it for you).
# Every 0.25 seconds it prints ONE line:
#     time  score  f0  ms  then the spectrum (0-8000 Hz, in dB)
# for example:  14:29:10 12.5 1438 24 -49 -56 -76 ...
#

import time

import numpy as np
import sounddevice as sd

from harmonic import harmonic_score, spectrum_db, THRESHOLD
from led import led_on, led_off

MIC_NAME = "googlevoicehat"      # the INMP441 sound card
RATE = 48000
STEP = RATE // 4                 # a new line every 0.25 s
SHOW_MAX_HZ = 8000               # highest frequency sent for the spectrogram

# Find the microphone
mic = None
for number, device in enumerate(sd.query_devices()):
    if MIC_NAME in device["name"]:
        mic = number

try:
    with sd.InputStream(device=mic, samplerate=RATE, channels=2) as stream:
        stream.read(RATE)                      # skip the first second: the mic is noisy at start
        data, _ = stream.read(RATE)
        last_second = data[:, 0]               # start with one full second (left channel = INMP441)

        while True:
            data, _ = stream.read(STEP)        # a quarter of a second of new sound
            new_sound = data[:, 0]
            last_second = np.concatenate([last_second[STEP:], new_sound])    # keep only the last 1 s

            start = time.time()
            score, f0 = harmonic_score(last_second, RATE)
            ms = round((time.time() - start) * 1000)

            if score >= THRESHOLD:                  # LED on the Pi shows the decision too
                led_on()
            else:
                led_off()

            freqs, db = spectrum_db(new_sound, RATE)
            spectrum = db[freqs <= SHOW_MAX_HZ]          # only 0-8000 Hz

            numbers = " ".join(str(round(value)) for value in spectrum)
            print(time.strftime("%H:%M:%S"), round(score, 1), round(f0), ms, numbers, flush=True)
except (KeyboardInterrupt, BrokenPipeError):     # stopped, or the dashboard was closed
    led_off()
