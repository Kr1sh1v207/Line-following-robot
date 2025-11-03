#!/usr/bin/env python3
"""
Motor connection test script using gpiozero
Left motor: GPIO 7, 8
Right motor: GPIO 11, 13
"""

from gpiozero import OutputDevice
import time

# Motor GPIO pins (BCM numbering)
left_pin1 = OutputDevice(7)
left_pin2 = OutputDevice(8)
right_pin1 = OutputDevice(11)
right_pin2 = OutputDevice(13)

def stop_all():
    """Stop all motors"""
    left_pin1.off()
    left_pin2.off()
    right_pin1.off()
    right_pin2.off()

def left_motor_forward():
    """Run left motor forward"""
    left_pin1.on()
    left_pin2.off()

def left_motor_reverse():
    """Run left motor in reverse"""
    left_pin1.off()
    left_pin2.on()

def right_motor_forward():
    """Run right motor forward"""
    right_pin1.on()
    right_pin2.off()

def right_motor_reverse():
    """Run right motor in reverse"""
    right_pin1.off()
    right_pin2.on()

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

        print("\nAll tests completed successfully!")

    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    finally:
        stop_all()
        left_pin1.close()
        left_pin2.close()
        right_pin1.close()
        right_pin2.close()
        print("GPIO cleanup complete")

if __name__ == "__main__":
    test_motors()
