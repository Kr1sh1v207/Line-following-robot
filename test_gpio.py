#!/usr/bin/env python3
# Quick test to see which GPIO method works

print("Testing GPIO methods...")

# Test 1: gpiozero
try:
    from gpiozero import OutputDevice
    led = OutputDevice(15)
    led.on()
    print("✓ gpiozero works!")
    led.off()
    led.close()
except Exception as e:
    print(f"✗ gpiozero failed: {e}")

# Test 2: RPi.GPIO
try:
    import RPi.GPIO as GPIO
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(27, GPIO.OUT)
    GPIO.output(27, GPIO.HIGH)
    print("✓ RPi.GPIO works!")
    GPIO.output(27, GPIO.LOW)
    GPIO.cleanup()
except Exception as e:
    print(f"✗ RPi.GPIO failed: {e}")
