#
# check_file.py - check a recording, one second at a time: drone or no drone?
#
#     python check_file.py recordings/FILE.wav
#

import sys

import soundfile as sf

from harmonic import harmonic_score, THRESHOLD

# Read the recording
sound, rate = sf.read(sys.argv[1])
if sound.ndim == 2:
    sound = sound[:, 0]              # stereo: keep the left channel

# Check each second
seconds = len(sound) // rate
drone_seconds = 0
for s in range(seconds):
    one_second = sound[s * rate:(s + 1) * rate]
    score, f0 = harmonic_score(one_second, rate)
    if score >= THRESHOLD:
        print(s, "s   DRONE      f0 =", round(f0), "Hz   score =", round(score, 1))
        drone_seconds = drone_seconds + 1
    else:
        print(s, "s   no drone   score =", round(score, 1))

print("Summary:", drone_seconds, "of", seconds, "seconds = drone")
