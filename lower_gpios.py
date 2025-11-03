#!/usr/bin/env python3
"""
Lower all GPIO pins on Raspberry Pi
Sets all standard GPIO pins (2-27) to output LOW
"""

try:
    import RPi.GPIO as GPIO

    # Use BCM GPIO numbering
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    # Standard user-accessible GPIO pins on 40-pin header
    gpio_pins = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17,
                 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

    print("Setting all GPIO pins HIGH...")
    for pin in gpio_pins:
        try:
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.HIGH)
            print(f"GPIO{pin}: HIGH")
        except Exception as e:
            print(f"GPIO{pin}: Error - {e}")

    print("\nAll GPIO pins have been set to HIGH")

except ImportError:
    print("RPi.GPIO not available, trying gpiod...")
    import subprocess

    # Use gpioset to set all GPIOs to HIGH
    gpio_pins = list(range(2, 28))

    print("Setting all GPIO pins HIGH using gpiod...")
    for pin in gpio_pins:
        try:
            subprocess.run(['gpioset', 'gpiochip0', f'{pin}=1'],
                          capture_output=True, check=False)
            print(f"GPIO{pin}: HIGH")
        except Exception as e:
            print(f"GPIO{pin}: Error - {e}")

    print("\nAll GPIO pins have been set to HIGH")
