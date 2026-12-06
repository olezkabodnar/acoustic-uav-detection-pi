#
# listen.py - listen to the INMP441 microphone and say every second: drone or no drone?
#
#     python listen.py          (Ctrl+C to stop)
#

import time

import sounddevice as sd

from harmonic import harmonic_score, THRESHOLD
from led import led_on, led_off

MIC_NAME = "googlevoicehat"      # the INMP441 sound card
RATE = 48000

# Find the microphone
mic = None
for number, device in enumerate(sd.query_devices()):
    if MIC_NAME in device["name"]:
        mic = number

# Listen, one second at a time
print("Listening... (Ctrl+C to stop)")
try:
    with sd.InputStream(device=mic, samplerate=RATE, channels=2) as stream:
        stream.read(RATE)                      # skip the first second: the mic is noisy at start
        while True:
            data, _ = stream.read(RATE)        # one second of sound
            sound = data[:, 0]                 # left channel = INMP441

            start = time.time()
            score, f0 = harmonic_score(sound, RATE)
            ms = round((time.time() - start) * 1000)    # how long the Pi needed to decide

            now = time.strftime("%H:%M:%S")
            if score >= THRESHOLD:
                led_on()
                print(now, "  DRONE      f0 =", round(f0), "Hz   score =", round(score, 1), "  (", ms, "ms )")
            else:
                led_off()
                print(now, "  no drone   score =", round(score, 1), "  (", ms, "ms )")
except KeyboardInterrupt:
    led_off()
    print("Stopped.")
