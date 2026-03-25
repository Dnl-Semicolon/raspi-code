#!/usr/bin/env python3
from gpiozero import DigitalInputDevice, DigitalOutputDevice
import cv2
import base64
import json
import time
from io import BytesIO
from PIL import Image
from openai import OpenAI

# --- Pin Configuration ---
DOUT = 5
SCK = 6
STEP_PIN = 17
DIR_PIN = 27
ENABLE_PIN = 22

# --- Hardware Setup ---
dout = DigitalInputDevice(DOUT)
sck = DigitalOutputDevice(SCK)
step_pin = DigitalOutputDevice(STEP_PIN)
dir_pin = DigitalOutputDevice(DIR_PIN)
enable_pin = DigitalOutputDevice(ENABLE_PIN, active_high=False, initial_value=False)

# --- Constants ---
STEPS_PER_MM = 100
STEP_DELAY = 0.0015
SCALE = 462.425
TOTAL_DISTANCE = 280
HALF_DISTANCE = 140

client = OpenAI()

SYSTEM_PROMPT = """
You are an AI vision assistant for a smart recycling bin.
Detect if there is a beverage cup or bottle in the image.
Respond with ONLY valid JSON:
{
  "is_cup": bool,
  "confidence": float
}
"""

def read_hx711():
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
    dir_pin.value = 0 if distance_mm >= 0 else 1  # Reversed direction
    
    enable_stepper()
    for _ in range(steps):
        step_pin.on()
        time.sleep(STEP_DELAY)
        step_pin.off()
        time.sleep(STEP_DELAY)
    disable_stepper()

def wait_for_weight_change(baseline_weight, threshold=5):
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

def capture_frame():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return None
    
    ret, frame = cap.read()
    cap.release()
    return frame if ret else None

def frame_to_base64_jpeg(frame):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(rgb)
    buffer = BytesIO()
    pil_img.save(buffer, format="JPEG")
    img_bytes = buffer.getvalue()
    b64 = base64.b64encode(img_bytes).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"

def detect_cup():
    frame = capture_frame()
    if frame is None:
        return False
    
    try:
        b64_image = frame_to_base64_jpeg(frame)
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": [
                    {"type": "text", "text": "Detect cup/bottle in this image."},
                    {"type": "image_url", "image_url": {"url": b64_image}}
                ]}
            ],
            max_tokens=100
        )
        
        result = json.loads(response.choices[0].message.content)
        return result.get("is_cup", False)
    except:
        return False

# --- Main Program ---
print("Initializing system...")

# Tare the scale
print("Taring scale...")
time.sleep(1)
offset = sum(read_hx711() for _ in range(20)) / 20
print(f"Tare complete. Offset = {offset}")

print("System ready. Camera monitoring for cups/bottles...")

try:
    while True:
        # Camera detection
        if detect_cup():
            print("Cup/bottle detected! Starting cycle...")
            
            # Stage 1: Check for straw/lid weight
            baseline_weight = read_weight()
            print(f"Initial weight: {round(baseline_weight)} g")
            
            # Move to stage 2
            print("Moving to stage 2...")
            move_mm(HALF_DISTANCE)
            time.sleep(3)
            
            # Weight check at stage 2
            stage2_weight = wait_for_weight_change(baseline_weight)
            print(f"Stage 2 weight confirmed (3x): {stage2_weight} g")
            
            # Move to end (stage 3)
            print("Moving to end position...")
            move_mm(HALF_DISTANCE)
            time.sleep(3)
            
            # Weight check at stage 3
            baseline_weight = read_weight()
            stage3_weight = wait_for_weight_change(baseline_weight)
            print(f"Stage 3 weight confirmed (3x): {stage3_weight} g")
            
            # Return to start
            print("Returning to start...")
            move_mm(-TOTAL_DISTANCE)
            time.sleep(2)
            
            print("Cycle complete. Ready for next detection.\n")
        
        time.sleep(1)  # Check camera every second

except KeyboardInterrupt:
    disable_stepper()
    print("\nSystem stopped.")