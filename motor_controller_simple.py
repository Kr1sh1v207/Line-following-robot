#!/usr/bin/env python3
"""
Motor Controller using subprocess and pinctrl for GPIO control
Works on all Raspberry Pi models including Pi 5
"""

from flask import Flask, render_template_string, jsonify, request, Response
import threading
import json
import os
import subprocess
import io
from datetime import datetime
from time import sleep
from PIL import Image
import numpy as np

app = Flask(__name__)

# GPIO configuration using pinctrl
GPIO_PINS = [2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

# Settings file
SETTINGS_FILE = '/home/pi/motion_settings.json'

# Default motion configuration
motion_config = {
    'forward_gpios': [],
    'backward_gpios': [],
    'left_gpios': [],
    'right_gpios': []
}

# Store GPIO test states
gpio_test_states = {}

# Lock for thread safety
gpio_lock = threading.Lock()

# Line follower state
line_follower_active = False
line_follower_thread = None
line_follower_lock = threading.Lock()

# GPIO control functions using pinctrl
def gpio_setup(pin, mode='output'):
    """Setup GPIO pin"""
    try:
        subprocess.run(['pinctrl', 'set', str(pin), 'op'], check=True, capture_output=True)
        return True
    except:
        return False

def gpio_output(pin, state):
    """Set GPIO pin high or low"""
    try:
        value = 'dh' if state else 'dl'
        subprocess.run(['pinctrl', 'set', str(pin), 'op', value], check=True, capture_output=True)
        return True
    except Exception as e:
        print(f"GPIO {pin} error: {e}")
        return False

# Load settings
def load_settings():
    global motion_config
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                loaded_config = json.load(f)
                motion_config = {
                    'forward_gpios': loaded_config.get('forward_gpios', []),
                    'backward_gpios': loaded_config.get('backward_gpios', []),
                    'left_gpios': loaded_config.get('left_gpios', []),
                    'right_gpios': loaded_config.get('right_gpios', [])
                }
                print(f"Loaded settings: {motion_config}")
        except Exception as e:
            print(f"Error loading settings: {e}")

# Save settings
def save_settings():
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(motion_config, f)
        print(f"Saved settings: {motion_config}")
    except Exception as e:
        print(f"Error saving settings: {e}")

# Initialize GPIO
def init_gpios():
    global gpio_test_states
    with gpio_lock:
        for pin in GPIO_PINS:
            if gpio_setup(pin):
                gpio_output(pin, False)
                gpio_test_states[pin] = False
            else:
                gpio_test_states[pin] = None

# Stop all GPIOs
def stop_all_gpios():
    with gpio_lock:
        for pin in GPIO_PINS:
            try:
                gpio_output(pin, False)
                if pin in gpio_test_states and gpio_test_states[pin] is not None:
                    gpio_test_states[pin] = False
            except:
                pass

load_settings()
init_gpios()

print("GPIO Controller initialized successfully!")
print(f"Motor config: {motion_config}")
