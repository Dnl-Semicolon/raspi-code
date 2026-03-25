import time
import board
import digitalio
from adafruit_servokit import ServoKit

# Setup PCA9685 (16 channels)
kit = ServoKit(channels=16)

# Setup IR sensor on GPIO 17
ir_sensor = digitalio.DigitalInOut(board.D17)
ir_sensor.direction = digitalio.Direction.INPUT

# Helper: disable PWM (force stop)
def disable_pwm(channel):
    kit._pca.channels[channel].duty_cycle = 0

# --- Initialization ---
print("Initializing... Force-stopping all servos.")
for ch in range(6):
    disable_pwm(ch)
time.sleep(2)

print("Starting sequence...")

# --- Motors 0 & 1 (MG996R 360°) ---
print("Motors 0 & 1 will run continuously, only stop when IR sensor detects.")
kit.continuous_servo[0].throttle = 1.0  # running forward
kit.continuous_servo[1].throttle = 1.0

# --- Motors 2 & 3 (SG90 360° test) ---
for ch in [2, 3]:
    print(f"Testing SG90 360 on channel {ch}")
    kit.continuous_servo[ch].throttle = 1.0
    time.sleep(2)
    kit.continuous_servo[ch].throttle = -1.0
    time.sleep(2)
    disable_pwm(ch)
    print(f"Stopped channel {ch}")
    time.sleep(1)

# --- Motors 4 & 5 (SG90 180° test) ---
for ch in [4, 5]:
    print(f"Testing SG90 180 on channel {ch}")
    kit.servo[ch].angle = 0
    time.sleep(2)
    kit.servo[ch].angle = 180
    time.sleep(2)
    disable_pwm(ch)  # releases holding torque
    print(f"Stopped channel {ch}")
    time.sleep(1)

# --- Loop for IR control of motors 0 & 1 ---
print("Entering IR sensor monitoring loop...")
try:
    while True:
        if not ir_sensor.value:  # Object detected
            print("IR detected → Stopping motors 0 & 1")
            disable_pwm(0)
            disable_pwm(1)
        else:
            kit.continuous_servo[0].throttle = 1.0
            kit.continuous_servo[1].throttle = 1.0
        time.sleep(0.1)

except KeyboardInterrupt:
    print("Exiting... Force-stopping all motors.")
    for ch in range(6):
        disable_pwm(ch)
