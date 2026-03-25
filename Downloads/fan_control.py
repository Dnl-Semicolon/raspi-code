import lgpio
import time

# GPIO pins (BCM numbering)
PWM_PIN = 15     # GPIO15 -> physical pin 10
FREQ    = 10000   # 1 kHz PWM; accepted by lgpio and OK for most fans

# Open the first GPIO chip
CHIP = lgpio.gpiochip_open(0)

# Claim the PWM pin as output
lgpio.gpio_claim_output(CHIP, PWM_PIN)

def set_fan_speed(percent: float):
    """
    Set fan speed as a percentage (0–100).
    0   = off
    100 = full speed
    """
    # Clamp to 0–100
    if percent < 0:
        percent = 0
    if percent > 100:
        percent = 100

    # Apply PWM on GPIO15
    # tx_pwm(chip_handle, gpio, frequency_hz, duty_cycle_percent)
    lgpio.tx_pwm(CHIP, PWM_PIN, FREQ, percent)
    print(f"[INFO] Fan duty set to {percent:.1f}% at {FREQ} Hz")

def main():
    try:
        print("P8 Max fan control ready.")
        print("Enter speed 0–100, or 'q' to quit.\n")

        # Start at 20% so you can immediately see if it reacts
        set_fan_speed(20)

        while True:
            val = input("Fan speed (0–100 or q): ").strip().lower()

            if val == "q":
                break

            try:
                duty = float(val)
            except ValueError:
                print("Please enter a number between 0 and 100, or 'q'.")
                continue

            set_fan_speed(duty)
            # Little delay just so changes feel snappy but stable
            time.sleep(0.1)

    except KeyboardInterrupt:
        pass
    finally:
        print("\n[INFO] Stopping fan and releasing GPIO...")
        # Stop PWM on that pin
        lgpio.tx_pwm(CHIP, PWM_PIN, 0, 0)
        lgpio.gpiochip_close(CHIP)
        print("[INFO] Done.")

if __name__ == "__main__":
    main()
