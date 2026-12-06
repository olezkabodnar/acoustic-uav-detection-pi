#
# led.py - switch the alert LED on GPIO 5 on or off.
#
# Wiring: GPIO 5 (pin 29) -> resistor -> LED -> GND (pin 30)
# It uses the Pi's own "pinctrl" command, so no extra Python library is needed.
#

import subprocess

LED_PIN = "5"


def led_on():
    subprocess.run(["pinctrl", "set", LED_PIN, "op", "dh"])     # dh = drive high = LED on


def led_off():
    subprocess.run(["pinctrl", "set", LED_PIN, "op", "dl"])     # dl = drive low = LED off
