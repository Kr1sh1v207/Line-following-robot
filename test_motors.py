#!/usr/bin/env python3
"""
Motor connection test script
Left motor: GPIO 7, 8
Right motor: GPIO 11, 13
"""

import RPi.GPIO as GPIO
import time

# Motor GPIO pins
LEFT_MOTOR_PIN1 = 7
LEFT_MOTOR_PIN2 = 8
RIGHT_MOTOR_PIN1 = 11
RIGHT_MOTOR_PIN2 = 13

def setup():
    """Initialize GPIO pins"""
    GPIO.setmode(GPIO.BCM)  # Use BCM GPIO numbering
    GPIO.setwarnings(False)

    # Setup all motor pins as outputs
    GPIO.setup(LEFT_MOTOR_PIN1, GPIO.OUT)
    GPIO.setup(LEFT_MOTOR_PIN2, GPIO.OUT)
    GPIO.setup(RIGHT_MOTOR_PIN1, GPIO.OUT)
    GPIO.setup(RIGHT_MOTOR_PIN2, GPIO.OUT)

    # Start with all motors stopped
    stop_all()

def stop_all():
    """Stop all motors"""
    GPIO.output(LEFT_MOTOR_PIN1, GPIO.LOW)
    GPIO.output(LEFT_MOTOR_PIN2, GPIO.LOW)
    GPIO.output(RIGHT_MOTOR_PIN1, GPIO.LOW)
    GPIO.output(RIGHT_MOTOR_PIN2, GPIO.LOW)

def left_motor_forward():
    """Run left motor forward"""
    GPIO.output(LEFT_MOTOR_PIN1, GPIO.HIGH)
    GPIO.output(LEFT_MOTOR_PIN2, GPIO.LOW)

def left_motor_reverse():
    """Run left motor in reverse"""
    GPIO.output(LEFT_MOTOR_PIN1, GPIO.LOW)
    GPIO.output(LEFT_MOTOR_PIN2, GPIO.HIGH)

def right_motor_forward():
    """Run right motor forward"""
    GPIO.output(RIGHT_MOTOR_PIN1, GPIO.HIGH)
    GPIO.output(RIGHT_MOTOR_PIN2, GPIO.LOW)

def right_motor_reverse():
    """Run right motor in reverse"""
    GPIO.output(RIGHT_MOTOR_PIN1, GPIO.LOW)
    GPIO.output(RIGHT_MOTOR_PIN2, GPIO.HIGH)

def test_motors():
    """Test all motor directions"""
    try:
        print("Starting motor test...")
        print("=" * 50)

        # Test left motor forward
        print("\n[1/4] Testing LEFT motor FORWARD (BCM GPIO 7=HIGH, 8=LOW)")
        left_motor_forward()
        time.sleep(2)
        stop_all()
        time.sleep(1)

        # Test left motor reverse
        print("[2/4] Testing LEFT motor REVERSE (BCM GPIO 7=LOW, 8=HIGH)")
        left_motor_reverse()
        time.sleep(2)
        stop_all()
        time.sleep(1)

        # Test right motor forward
        print("[3/4] Testing RIGHT motor FORWARD (BCM GPIO 11=HIGH, 13=LOW)")
        right_motor_forward()
        time.sleep(2)
        stop_all()
        time.sleep(1)

        # Test right motor reverse
        print("[4/4] Testing RIGHT motor REVERSE (BCM GPIO 11=LOW, 13=HIGH)")
        right_motor_reverse()
        time.sleep(2)
        stop_all()

        print("\n" + "=" * 50)
        print("Motor test complete!")
        print("\nBoth motors running forward:")
        left_motor_forward()
        right_motor_forward()
        time.sleep(2)
        stop_all()

    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    finally:
        stop_all()
        GPIO.cleanup()
        print("GPIO cleanup complete")

if __name__ == "__main__":
    setup()
    test_motors()
