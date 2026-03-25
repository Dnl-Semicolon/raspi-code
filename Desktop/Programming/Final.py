#!/usr/bin/env python3
from gpiozero import DigitalInputDevice, DigitalOutputDevice
import time

# --- Pin Configuration ---
# Load cell HX711
DOUT = 5
SCK = 6
# Stepper motor
STEP_PIN = 17
DIR_PIN = 27
ENABLE_PIN = 22
# IR sensor
IR_PIN = 18

# --- Hardware Setup ---
dout = DigitalInputDevice(DOUT)
sck = DigitalOutputDevice(SCK)
step_pin = DigitalOutputDevice(STEP_PIN)
dir_pin = DigitalOutputDevice(DIR_PIN)
enable_pin = DigitalOutputDevice(ENABLE_PIN, active_high=False, initial_value=False)
ir_sensor = DigitalInputDevice(IR_PIN)

# --- Constants ---
STEPS_PER_MM = 100
STEP_DELAY_FORWARD = 0.0005
STEP_DELAY_REVERSE = 0.0003
SCALE = 462.425
TOTAL_DISTANCE = 280
HALF_DISTANCE = 140

def read_hx711():
    """Read 24-bit raw value from HX711"""
    while dout.value == 1:
        time.sleep(0.001)
    
    data = 0
    for _ in range(24):
        sck.on()
        data = (data << 1) | dout.value
        sck.off()
    
    sck.on()
    sck.off()
    
    if data & 0x800000:
        data -= 1 << 24
    return data

def read_weight():
    """Get current weight reading"""
    raw = sum(read_hx711() for _ in range(5)) / 5
    net = raw - offset
    return net / SCALE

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
    
    if distance_mm >= 0:  # Forward - fast speed
        for _ in range(steps):
            step_pin.on()
            time.sleep(STEP_DELAY_FORWARD)
            step_pin.off()
            time.sleep(STEP_DELAY_FORWARD)
    else:  # Reverse - constant fast speed
        for _ in range(steps):
            step_pin.on()
            time.sleep(STEP_DELAY_REVERSE)
            step_pin.off()
            time.sleep(STEP_DELAY_REVERSE)
    
    disable_stepper()

def wait_for_weight_change(baseline_weight, threshold=5):
    """Wait for weight change detection - requires 3 consecutive same readings"""
    consecutive_count = 0
    last_weight = None
    
    while True:
        current_weight = round(read_weight())
        
        if abs(current_weight - baseline_weight) > threshold:
            if current_weight == last_weight:
                consecutive_count += 1
                if consecutive_count >= 3:
                    return current_weight
            else:
                consecutive_count = 1
                last_weight = current_weight
        else:
            consecutive_count = 0
            last_weight = None
            
        time.sleep(0.1)

# --- Main Program ---
print("Initializing system...")

# Tare the scale
print("Taring scale...")
time.sleep(1)
offset = sum(read_hx711() for _ in range(20)) / 20
print(f"Tare complete. Offset = {offset}")

print("System ready. Waiting for weight change to start cycle...")

try:
    while True:
        print("Starting cycle...")
        
        # Move to half position
        print("Moving to half position...")
        move_mm(HALF_DISTANCE)
        time.sleep(3)
        
        # Move to end position
        print("Moving to end position...")
        move_mm(HALF_DISTANCE)
        time.sleep(3)
        
        # Return to original position
        print("Returning to original position...")
        move_mm(-TOTAL_DISTANCE)
        time.sleep(3)
        
        print("Cycle complete. Ready for next cycle.\n")
        time.sleep(1)

except KeyboardInterrupt:
    disable_stepper()
    print("\nSystem stopped.")