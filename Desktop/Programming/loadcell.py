from gpiozero import DigitalInputDevice, DigitalOutputDevice
import time

# --- Pin configuration for 3 load cells (BCM numbering) ---
LOADCELLS = [
    {"name": "LoadCell1", "dout": 5, "sck": 6, "scale": 462.425},
    {"name": "LoadCell2", "dout": 13, "sck": 19, "scale": 433.596},
    {"name": "LoadCell3", "dout": 26, "sck": 16, "scale": 436.365},
]

# --- HX711 class ---
class HX711:
    def __init__(self, dout_pin, sck_pin, scale_factor):
        self.dout = DigitalInputDevice(dout_pin)
        self.sck = DigitalOutputDevice(sck_pin)
        self.scale = scale_factor
        self.offset = 0

    def read_raw(self):
        while self.dout.value == 1:   # wait until ready
            time.sleep(0.001)

        data = 0
        for _ in range(24):
            self.sck.on()
            data = (data << 1) | self.dout.value
            self.sck.off()

        self.sck.on()
        self.sck.off()

        if data & 0x800000:  # convert signed 24-bit
            data -= 1 << 24

        return data

    def read_average(self, n=10):
        return sum(self.read_raw() for _ in range(n)) / n

    def tare(self, samples=20):
        print(f"Taring {self}... remove weight")
        time.sleep(1)
        self.offset = self.read_average(samples)
        print(f"Tare complete: offset={self.offset}")

    def get_weight(self, samples=5):
        raw = self.read_average(samples)
        net = raw - self.offset
        weight = net / self.scale
        return round(weight)

    def __str__(self):
        return f"HX711(scale={self.scale})"


# --- Initialize 3 load cells ---
cells = []
for cfg in LOADCELLS:
    hx = HX711(cfg["dout"], cfg["sck"], cfg["scale"])
    hx.tare()
    cells.append((cfg["name"], hx))

print("\nWeighing... (Ctrl+C to stop)")
try:
    while True:
        readings = []
        for name, hx in cells:
            w = hx.get_weight()
            readings.append(f"{name}: {w} g")
        print(" | ".join(readings))
        time.sleep(0.5)
except KeyboardInterrupt:
    print("\nStopped.")
