from gpiozero import DigitalInputDevice
from time import sleep

ir_sensor = DigitalInputDevice(18)

try:
    while True:
        if not ir_sensor.is_active:
            print("Detected")
        else:
            print("Waiting")
        sleep(0.1)
except KeyboardInterrupt:
    pass