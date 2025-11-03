#!/usr/bin/env python3
"""
Pulse all GPIO pins every 3 seconds
Pattern: HIGH -> LOW -> HIGH
"""

import time

try:
    import RPi.GPIO as GPIO

    # Use BCM GPIO numbering
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    # Standard user-accessible GPIO pins on 40-pin header
    gpio_pins = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17,
                 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

    # Setup all pins as outputs
    print("Setting up GPIO pins...")
    active_pins = []
    for pin in gpio_pins:
        try:
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.HIGH)
            active_pins.append(pin)
        except Exception as e:
            print(f"GPIO{pin}: Skipped - {e}")

    print(f"Active GPIOs: {active_pins}")
    print("\nPulsing GPIOs every 3 seconds (HIGH → LOW → HIGH)")
    print("Press Ctrl+C to stop\n")

    try:
        while True:
            # Set HIGH
            for pin in active_pins:
                GPIO.output(pin, GPIO.HIGH)
            print(f"[{time.strftime('%H:%M:%S')}] All GPIOs → HIGH")

            time.sleep(1.5)

            # Set LOW
            for pin in active_pins:
                GPIO.output(pin, GPIO.LOW)
            print(f"[{time.strftime('%H:%M:%S')}] All GPIOs → LOW")

            time.sleep(1.5)

            # Set HIGH again
            for pin in active_pins:
                GPIO.output(pin, GPIO.HIGH)
            print(f"[{time.strftime('%H:%M:%S')}] All GPIOs → HIGH")

            time.sleep(3)  # Wait 3 seconds before next cycle

    except KeyboardInterrupt:
        print("\n\nStopping pulse...")
        # Clean up - set all to LOW
        for pin in active_pins:
            GPIO.output(pin, GPIO.LOW)
        GPIO.cleanup()
        print("All GPIOs set to LOW and cleaned up")

except ImportError:
    print("Error: RPi.GPIO module not found")
    print("Install with: sudo apt-get install python3-rpi.gpio")
