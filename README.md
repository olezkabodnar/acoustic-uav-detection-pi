# Acoustic UAV detection on a Raspberry Pi

Final year project: a Raspberry Pi 4 with an INMP441 microphone that listens and says if a small drone is nearby.
It looks for the propeller tone f0 together with 2·f0 and 3·f0 (harmonic detector).

The laptop dashboard is in a separate repo: https://github.com/olezkabodnar/FYP-Dashboard

## Files

| File | What it does |
|---|---|
| `harmonic.py` | The detector: `harmonic_score()` gives a score (dB) and f0 for one second of sound |
| `check_file.py` | Checks a recording, one line per second: drone or no drone |
| `listen.py` | Listens live and prints drone / no drone every second, lights the LED |
| `send_to_dashboard.py` | Same as listen.py, but sends a line every 0.25 s to the laptop dashboard |
| `led.py` | Turns the LED on GPIO 5 on and off |
| `record.py` | Records from the microphone to `recordings/` (WAV + JSON with the UTC start time) |
| `spectrogram.py` | Makes spectrogram pictures of recordings into `outputs/spectrograms/` |
| `recordings/` | My recordings (drone, background) |
| `outputs/` | Spectrogram pictures |

## Hardware

- Raspberry Pi 4, Raspberry Pi OS (Debian 13)
- INMP441 I2S MEMS microphone
- Red LED + resistor (optional)
- Drone used for testing: BetaFPV Cetus Pro

INMP441 wiring:

| INMP441 | Raspberry Pi |
|---|---|
| VDD | Pin 1 (3.3 V) |
| GND | Pin 6 (GND) |
| SCK | Pin 12 (GPIO 18) |
| WS | Pin 35 (GPIO 19) |
| SD | Pin 38 (GPIO 20) |
| L/R | Pin 39 (GND), so the mic is the left channel |

LED: GPIO 5 (pin 29) -> resistor -> LED -> GND (pin 14).

## Setup

1. Turn on I2S and the microphone. Add these lines at the end of `/boot/firmware/config.txt` and reboot:

   ```
   dtparam=i2s=on
   dtoverlay=googlevoicehat-soundcard
   gpio=5=op,dl
   ```

   The last line keeps the LED off when the Pi starts.

2. Check the mic is there (the card name has `googlevoicehat` in it):

   ```
   arecord -l
   ```

3. Get the code and make the Python environment:

   ```
   git clone https://github.com/olezkabodnar/acoustic-uav-detection-pi.git fyp
   cd fyp
   sudo apt install libportaudio2
   python3 -m venv .venv
   .venv/bin/pip install numpy scipy sounddevice soundfile matplotlib
   ```

   (I used Python 3.13, numpy 2.5, scipy 1.18, sounddevice 0.5, soundfile 0.14, matplotlib 3.11.)

## How to run

All commands are run on the Pi, in the `fyp` folder.

Live detection (Ctrl+C to stop):

```
.venv/bin/python listen.py
```

Check a recording:

```
.venv/bin/python check_file.py recordings/2026-12-04T19-42-17Z_drone_armed.wav
```

Record (10 seconds, with a label at the end of the file name):

```
.venv/bin/python record.py 10 throttle_low
```

Make spectrograms:

```
.venv/bin/python spectrogram.py recordings/*.wav
```

Live dashboard on the laptop: see the dashboard repo. It runs `send_to_dashboard.py` on the Pi over ssh, so you don't start it by hand.

Only one script can use the microphone at a time, so stop `listen.py` before you record or start the dashboard.

## Settings

In `harmonic.py`:

- `F0_MIN = 800`, `F0_MAX = 3000`: the range of base tones it looks for (Hz). The Cetus Pro is about 1000-1550 Hz. A bigger drone needs a lower F0_MIN.
- `THRESHOLD = 9`: score (dB) needed to say "drone".

## Known limits

- Tested indoors with one drone so far.
- Voice and music also have harmonics, so sometimes they trigger it.
- A single motor with a propeller also triggers it.
