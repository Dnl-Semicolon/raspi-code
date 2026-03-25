#!/usr/bin/env python3
from gpiozero import DigitalOutputDevice
import time

# Stepper motor pins
STEP_PIN = 17
DIR_PIN = 27
ENABLE_PIN = 22

# Hardware setup
step_pin = DigitalOutputDevice(STEP_PIN)
dir_pin = DigitalOutputDevice(DIR_PIN)
enable_pin = DigitalOutputDevice(ENABLE_PIN, active_high=False, initial_value=False)

# Constants
STEPS_PER_MM = 100
STEP_DELAY = 0.0015
TOTAL_DISTANCE = 280
HALF_DISTANCE = 140

def enable_stepper():
    enable_pin.on()
    time.sleep(0.02)

def disable_stepper():
    enable_pin.off()
    time.sleep(0.02)

def move_mm(distance_mm):
    steps = int(abs(distance_mm) * STEPS_PER_MM)
    dir_pin.value = 0 if distance_mm >= 0 else 1
    
    enable_stepper()
    for _ in range(steps):
        step_pin.on()
        time.sleep(STEP_DELAY)
        step_pin.off()
        time.sleep(STEP_DELAY)
    disable_stepper()

try:
    while True:
        print("Moving in reverse...")
        move_mm(-TOTAL_DISTANCE)
        time.sleep(1)

except KeyboardInterrupt:
    disable_stepper()
    print("\nSystem stopped.")