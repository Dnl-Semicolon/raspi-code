#!/usr/bin/env python3
import RPi.GPIO as GPIO
import time

# Setup
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# Pins
STEP = 17
DIR = 27
EN = 22

GPIO.setup(STEP, GPIO.OUT)
GPIO.setup(DIR, GPIO.OUT)
GPIO.setup(EN, GPIO.OUT)

# Enable driver (LOW = enabled)
GPIO.output(EN, GPIO.LOW)
print("Driver enabled")

# Set direction
GPIO.output(DIR, GPIO.HIGH)
print("Direction set")

try:
    print("Stepping motor...")
    for i in range(400):
        GPIO.output(STEP, GPIO.HIGH)
        time.sleep(0.01)
        GPIO.output(STEP, GPIO.LOW)
        time.sleep(0.01)
        if i % 100 == 0:
            print(f"Step {i}")
    
    print("Reversing...")
    GPIO.output(DIR, GPIO.LOW)
    
    for i in range(400):
        GPIO.output(STEP, GPIO.HIGH)
        time.sleep(0.01)
        GPIO.output(STEP, GPIO.LOW)
        time.sleep(0.01)
        if i % 100 == 0:
            print(f"Step {i}")

except KeyboardInterrupt:
    print("Stopped")
finally:
    GPIO.output(EN, GPIO.HIGH)  # Disable
    GPIO.cleanup()
    print("Cleanup done")