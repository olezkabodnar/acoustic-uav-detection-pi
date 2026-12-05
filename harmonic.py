#
# harmonic.py - the drone detector.
#
# A drone's propellers make a base tone f0 plus its multiples 2*f0 and 3*f0.
# harmonic_score() looks at one second of sound and says how strongly that pattern is there.
# The other scripts (check_file.py, listen.py, send_to_dashboard.py) all use this file.
#

import numpy as np
from scipy import signal
from scipy.ndimage import median_filter

# ---------- Settings ----------
F0_MIN = 800       # lowest base tone to look for (Hz). The Cetus Pro's tone is about 1000-1550 Hz
F0_MAX = 3000      # highest base tone to look for (Hz)
THRESHOLD = 9      # score (dB) needed to say "drone"


def spectrum_db(sound, rate):
    # How strong each frequency is, in dB (average of short FFTs over the sound)
    freqs, power = signal.welch(sound, fs=rate, nperseg=4096)
    db = 10 * np.log10(power + 1e-20)
    return freqs, db


def harmonic_score(sound, rate):
    # Step 1: the spectrum
    freqs, db = spectrum_db(sound, rate)
    step = freqs[1]                       # Hz between two frequencies in the spectrum

    # Step 2: how much each frequency sticks out above its neighbours (150 Hz each side)
    size = int(300 / step)
    if size % 2 == 0:
        size = size + 1                   # the median filter needs an odd size
    neighbours = median_filter(db, size=size)
    stick_out = np.maximum(db - neighbours, 0)

    # Step 3: try every base tone f0, and average how much f0, 2*f0 and 3*f0 stick out
    highest_f0 = min(F0_MAX, rate * 0.95 / 6)   # 3*f0 must stay below the top of the spectrum
    best_score = 0
    best_f0 = 0
    for f0 in np.arange(F0_MIN, highest_f0, step):
        score = 0
        for k in (1, 2, 3):
            i = int(round(k * f0 / step))        # where k*f0 is in the spectrum
            score = score + max(stick_out[i - 1:i + 2])   # allow the tone to be 1 step off
        score = score / 3
        if score > best_score:
            best_score = score
            best_f0 = f0

    return best_score, best_f0
