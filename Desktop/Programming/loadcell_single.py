from gpiozero import DigitalInputDevice, DigitalOutputDevice
import time

# --- Pin configuration (BCM numbering) ---
DOUT = 5   # HX711 DT
SCK  = 6   # HX711 SCK

# Setup HX711 pins
dout = DigitalInputDevice(DOUT)
sck  = DigitalOutputDevice(SCK)

def read_hx711():
    """Read 24-bit raw value from HX711"""
    while dout.value == 1:   # wait until ready
        time.sleep(0.001)

    data = 0
    for _ in range(24):
        sck.on()
        data = (data << 1) | dout.value
        sck.off()

    # 1 more pulse for gain=128
    sck.on()
    sck.off()

    # Convert signed 24-bit
    if data & 0x800000:
        data -= 1 << 24

    return data

def read_average(n=10):
    """Average multiple readings for stability"""
    return sum(read_hx711() for _ in range(n)) / n


# --- Step 1: Tare ---
print("Taring... remove all weight")
time.sleep(2)
offset = read_average(20)
print(f"Tare complete. Offset = {offset}")

# --- Step 2: Use calibrated scale factor ---
SCALE = 462.425   # <-- replace with scale factor from calibration step

# --- Step 3: Weighing loop ---
print("\nWeighing... (Ctrl+C to stop)")
try:
    while True:
        raw = read_average(5)
        net = raw - offset
        weight = net / SCALE
        weight_rounded = round(weight)   # no decimals
        print(f"{weight_rounded} g")
        time.sleep(0.5)
except KeyboardInterrupt:
    print("\nStopped.")
