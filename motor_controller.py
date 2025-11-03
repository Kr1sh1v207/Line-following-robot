#!/usr/bin/env python3
"""
Motion Controller Web Application
A Flask web application to control robot motion via GPIO pins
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
import lgpio
from picamera2 import Picamera2
from picamera2.encoders import MJPEGEncoder
from picamera2.outputs import FileOutput

app = Flask(__name__)

# GPIO configuration using lgpio
GPIO_PINS = [2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

# Open GPIO chip (much faster than subprocess)
gpio_chip = None
try:
    gpio_chip = lgpio.gpiochip_open(0)
except Exception as e:
    print(f"Error opening GPIO chip: {e}")

# GPIO control functions using lgpio
def gpio_setup(pin, mode='output'):
    """Setup GPIO pin"""
    try:
        if gpio_chip is not None:
            lgpio.gpio_claim_output(gpio_chip, pin)
            return True
        return False
    except:
        return False

def gpio_output(pin, state):
    """Set GPIO pin high or low"""
    try:
        if gpio_chip is not None:
            lgpio.gpio_write(gpio_chip, pin, 1 if state else 0)
            return True
        return False
    except Exception as e:
        print(f"GPIO {pin} error: {e}")
        return False

# Settings file
SETTINGS_FILE = '/home/pi/motion_settings.json'

# Default motion configuration - now supports multiple GPIOs per direction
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

# Camera lock to prevent simultaneous access
camera_lock = threading.Lock()
last_camera_error = None

# Load settings
def load_settings():
    global motion_config
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r') as f:
                loaded_config = json.load(f)
                # Ensure arrays for backward compatibility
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

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Robot Motion Controller</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1000px;
            margin: 0 auto;
        }

        h1 {
            color: white;
            text-align: center;
            margin-bottom: 30px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }

        .tabs {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-bottom: 30px;
            flex-wrap: wrap;
        }

        .tab-btn {
            padding: 12px 24px;
            font-size: 16px;
            border: none;
            border-radius: 8px 8px 0 0;
            cursor: pointer;
            font-weight: bold;
            background-color: rgba(255,255,255,0.2);
            color: white;
            transition: all 0.3s;
        }

        .tab-btn.active {
            background-color: white;
            color: #1e3c72;
        }

        .tab-content {
            display: none;
            background: white;
            border-radius: 12px;
            padding: 30px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
            max-height: 80vh;
            overflow-y: auto;
        }

        .tab-content.active {
            display: block;
        }

        /* Controller Tab */
        .controller-container {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 30px;
        }

        .dpad {
            display: grid;
            grid-template-columns: 80px 80px 80px;
            grid-template-rows: 80px 80px 80px;
            gap: 10px;
            margin: 20px 0;
        }

        .dpad-btn {
            border: none;
            border-radius: 12px;
            font-size: 24px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.2s;
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
            background: linear-gradient(145deg, #667eea, #764ba2);
            color: white;
        }

        .dpad-btn:active {
            transform: scale(0.95);
            box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        }

        .dpad-btn:disabled {
            background: #ccc;
            cursor: not-allowed;
            opacity: 0.5;
        }

        .dpad-up { grid-column: 2; grid-row: 1; }
        .dpad-left { grid-column: 1; grid-row: 2; }
        .dpad-center { grid-column: 2; grid-row: 2; background: #ef4444 !important; }
        .dpad-right { grid-column: 3; grid-row: 2; }
        .dpad-down { grid-column: 2; grid-row: 3; }

        .status-indicator {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 15px;
            background: #f3f4f6;
            border-radius: 8px;
            margin-top: 20px;
        }

        .status-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background-color: #10b981;
        }

        .status-dot.inactive {
            background-color: #6b7280;
        }

        /* Settings Tab */
        .settings-group {
            margin-bottom: 25px;
        }

        .settings-group h3 {
            color: #1e3c72;
            margin-bottom: 15px;
            font-size: 1.2em;
        }

        .gpio-select-row {
            padding: 15px;
            background: #f3f4f6;
            border-radius: 8px;
            margin-bottom: 15px;
        }

        .gpio-select-label {
            font-weight: 600;
            color: #374151;
            display: block;
            margin-bottom: 10px;
        }

        .gpio-multi-select {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
        }

        .gpio-checkbox {
            display: flex;
            align-items: center;
            padding: 6px 12px;
            background: white;
            border: 2px solid #d1d5db;
            border-radius: 6px;
            cursor: pointer;
            transition: all 0.2s;
        }

        .gpio-checkbox:hover {
            border-color: #667eea;
        }

        .gpio-checkbox input[type="checkbox"] {
            margin-right: 6px;
            cursor: pointer;
        }

        .gpio-checkbox input[type="checkbox"]:checked + span {
            color: #667eea;
            font-weight: bold;
        }

        .gpio-checkbox.selected {
            background: #ede9fe;
            border-color: #667eea;
        }

        .save-btn {
            width: 100%;
            padding: 15px;
            background: linear-gradient(145deg, #10b981, #059669);
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.3s;
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
            margin-top: 20px;
        }

        .save-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 12px rgba(0,0,0,0.3);
        }

        .info-box {
            background: #dbeafe;
            border-left: 4px solid #2563eb;
            padding: 15px;
            border-radius: 6px;
            margin-bottom: 20px;
        }

        .info-box p {
            color: #1e40af;
            line-height: 1.6;
        }

        .current-config {
            background: #f3f4f6;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }

        .current-config h4 {
            color: #374151;
            margin-bottom: 10px;
        }

        .config-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid #e5e7eb;
        }

        .config-item:last-child {
            border-bottom: none;
        }

        .config-label {
            color: #6b7280;
        }

        .config-value {
            font-weight: bold;
            color: #667eea;
        }

        /* Test GPIO Tab */
        .test-controls {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-bottom: 20px;
        }

        .test-btn {
            padding: 10px 20px;
            border: none;
            border-radius: 6px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.2s;
        }

        .test-btn.on-all {
            background-color: #10b981;
            color: white;
        }

        .test-btn.off-all {
            background-color: #ef4444;
            color: white;
        }

        .gpio-test-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 15px;
        }

        .gpio-test-card {
            background: #f9fafb;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            padding: 15px;
            transition: all 0.3s;
        }

        .gpio-test-card.active {
            border-color: #10b981;
            background: #ecfdf5;
        }

        .gpio-test-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }

        .gpio-test-number {
            font-weight: bold;
            color: #1e3c72;
            font-size: 1.1em;
        }

        .gpio-test-badge {
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 0.75em;
            font-weight: bold;
        }

        .badge-on {
            background-color: #10b981;
            color: white;
        }

        .badge-off {
            background-color: #6b7280;
            color: white;
        }

        .badge-error {
            background-color: #ef4444;
            color: white;
        }

        .gpio-test-toggle {
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .toggle-switch {
            position: relative;
            width: 50px;
            height: 28px;
        }

        .toggle-switch input {
            opacity: 0;
            width: 0;
            height: 0;
        }

        .toggle-slider {
            position: absolute;
            cursor: pointer;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: #ccc;
            transition: 0.3s;
            border-radius: 28px;
        }

        .toggle-slider:before {
            position: absolute;
            content: "";
            height: 20px;
            width: 20px;
            left: 4px;
            bottom: 4px;
            background-color: white;
            transition: 0.3s;
            border-radius: 50%;
        }

        input:checked + .toggle-slider {
            background-color: #10b981;
        }

        input:checked + .toggle-slider:before {
            transform: translateX(22px);
        }

        input:disabled + .toggle-slider {
            background-color: #ef4444;
            cursor: not-allowed;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 Robot Motion Controller</h1>

        <div class="tabs">
            <button class="tab-btn active" onclick="switchTab('controller')">Controller</button>
            <button class="tab-btn" onclick="switchTab('camera')">Camera</button>
            <button class="tab-btn" onclick="switchTab('linefollower')">Line Follower</button>
            <button class="tab-btn" onclick="switchTab('settings')">Settings</button>
            <button class="tab-btn" onclick="switchTab('test')">Test GPIOs</button>
        </div>

        <!-- Controller Tab -->
        <div id="controller" class="tab-content active">
            <div class="controller-container">
                <div class="current-config">
                    <h4>Current Motion Configuration:</h4>
                    <div class="config-item">
                        <span class="config-label">Forward:</span>
                        <span class="config-value" id="config-forward">Not Set</span>
                    </div>
                    <div class="config-item">
                        <span class="config-label">Backward:</span>
                        <span class="config-value" id="config-backward">Not Set</span>
                    </div>
                    <div class="config-item">
                        <span class="config-label">Left:</span>
                        <span class="config-value" id="config-left">Not Set</span>
                    </div>
                    <div class="config-item">
                        <span class="config-label">Right:</span>
                        <span class="config-value" id="config-right">Not Set</span>
                    </div>
                </div>

                <div class="dpad">
                    <button class="dpad-btn dpad-up" id="btn-forward"
                            onmousedown="activateMotion('forward')"
                            onmouseup="stopMotion()"
                            ontouchstart="activateMotion('forward')"
                            ontouchend="stopMotion()">▲<br>FWD</button>

                    <button class="dpad-btn dpad-left" id="btn-left"
                            onmousedown="activateMotion('left')"
                            onmouseup="stopMotion()"
                            ontouchstart="activateMotion('left')"
                            ontouchend="stopMotion()">◀<br>LEFT</button>

                    <button class="dpad-btn dpad-center" onclick="stopMotion()">STOP</button>

                    <button class="dpad-btn dpad-right" id="btn-right"
                            onmousedown="activateMotion('right')"
                            onmouseup="stopMotion()"
                            ontouchstart="activateMotion('right')"
                            ontouchend="stopMotion()">▶<br>RIGHT</button>

                    <button class="dpad-btn dpad-down" id="btn-backward"
                            onmousedown="activateMotion('backward')"
                            onmouseup="stopMotion()"
                            ontouchstart="activateMotion('backward')"
                            ontouchend="stopMotion()">▼<br>BACK</button>
                </div>

                <div class="status-indicator">
                    <div class="status-dot inactive" id="motion-status"></div>
                    <span id="motion-status-text">Motion Stopped</span>
                </div>
            </div>
        </div>

        <!-- Camera Tab -->
        <div id="camera" class="tab-content">
            <div class="controller-container">
                <h2 style="margin-bottom: 20px; color: #1e3c72;">Live Camera Feed</h2>
                <div style="width: 100%; max-width: 640px; margin: 0 auto; background: #000; border-radius: 12px; overflow: hidden; box-shadow: 0 8px 16px rgba(0,0,0,0.3);">
                    <img id="camera-stream" src="/camera/stream" style="width: 100%; height: auto; display: block;">
                </div>
                <div style="margin-top: 20px; text-align: center; color: #6b7280;">
                    <p>Live stream from Raspberry Pi Camera</p>
                </div>
            </div>
        </div>

        <!-- Line Follower Tab -->
        <div id="linefollower" class="tab-content">
            <div class="controller-container">
                <h2 style="margin-bottom: 20px; color: #1e3c72;">Autonomous Line Follower</h2>

                <div class="info-box">
                    <p><strong>How it works:</strong><br>
                    The robot always moves FORWARD. The camera detects the most dominant/visible color in the bottom half of the frame and steers LEFT or RIGHT to keep that color centered.
                    Perfect for following colored lines or paths!</p>
                </div>

                <div style="background: white; border-radius: 12px; padding: 30px; box-shadow: 0 8px 16px rgba(0,0,0,0.2); margin-bottom: 20px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
                        <div>
                            <h3 style="color: #1e3c72; margin-bottom: 10px;">Line Follower Mode</h3>
                            <p id="lf-status" style="color: #6b7280; font-size: 0.9em;">Status: Inactive</p>
                        </div>
                        <label class="toggle-switch" style="width: 80px; height: 40px;">
                            <input type="checkbox" id="lf-toggle" onchange="toggleLineFollower()">
                            <span class="toggle-slider" style="border-radius: 40px;"></span>
                        </label>
                    </div>

                    <div id="lf-info" style="display: none; margin-top: 20px; padding: 15px; background: #f3f4f6; border-radius: 8px;">
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                            <div>
                                <span style="color: #6b7280; font-size: 0.85em;">Detection Zone:</span>
                                <p id="lf-zone" style="font-weight: bold; color: #1e3c72; margin-top: 5px;">-</p>
                            </div>
                            <div>
                                <span style="color: #6b7280; font-size: 0.85em;">Current Direction:</span>
                                <p id="lf-direction" style="font-weight: bold; color: #1e3c72; margin-top: 5px;">-</p>
                            </div>
                        </div>
                        <div style="margin-top: 15px;">
                            <span style="color: #6b7280; font-size: 0.85em;">Dominant Color Strength:</span>
                            <div style="margin-top: 5px; background: #e5e7eb; border-radius: 10px; height: 10px; overflow: hidden;">
                                <div id="lf-intensity-bar" style="height: 100%; background: #667eea; width: 0%; transition: width 0.3s;"></div>
                            </div>
                        </div>
                    </div>
                </div>

                <div style="width: 100%; max-width: 640px; margin: 0 auto; background: #000; border-radius: 12px; overflow: hidden; box-shadow: 0 8px 16px rgba(0,0,0,0.3);">
                    <img src="/camera/stream" style="width: 100%; height: auto; display: block;">
                    <div id="lf-overlay" style="position: relative; margin-top: -10px; padding: 10px; background: rgba(0,0,0,0.7); color: white; text-align: center; font-size: 0.85em;">
                        Camera analyzing bottom half - Following dominant color
                    </div>
                </div>
            </div>
        </div>

        <!-- Settings Tab -->
        <div id="settings" class="tab-content">
            <div class="info-box">
                <p><strong>Configure your motion GPIOs:</strong><br>
                Select one or more GPIO pins to control each direction. You can assign multiple GPIOs to work together for each motion.</p>
            </div>

            <div class="settings-group">
                <h3>Motion GPIO Configuration</h3>

                <div class="gpio-select-row">
                    <span class="gpio-select-label">Forward Motion GPIOs:</span>
                    <div class="gpio-multi-select" id="forward-gpios"></div>
                </div>

                <div class="gpio-select-row">
                    <span class="gpio-select-label">Backward Motion GPIOs:</span>
                    <div class="gpio-multi-select" id="backward-gpios"></div>
                </div>

                <div class="gpio-select-row">
                    <span class="gpio-select-label">Left Motion GPIOs:</span>
                    <div class="gpio-multi-select" id="left-gpios"></div>
                </div>

                <div class="gpio-select-row">
                    <span class="gpio-select-label">Right Motion GPIOs:</span>
                    <div class="gpio-multi-select" id="right-gpios"></div>
                </div>

                <button class="save-btn" onclick="saveSettings()">Save Configuration</button>
            </div>
        </div>

        <!-- Test GPIO Tab -->
        <div id="test" class="tab-content">
            <div class="info-box">
                <p><strong>Test Individual GPIOs:</strong><br>
                Toggle individual GPIO pins ON/OFF to test connections before configuring them for motion control.</p>
            </div>

            <div class="test-controls">
                <button class="test-btn on-all" onclick="testAllGPIOs(true)">Turn All ON</button>
                <button class="test-btn off-all" onclick="testAllGPIOs(false)">Turn All OFF</button>
            </div>

            <div class="gpio-test-grid" id="gpioTestGrid"></div>
        </div>
    </div>

    <script>
        const gpioPins = {{ gpio_pins | tojson }};
        let currentConfig = {};

        // Switch tabs
        function switchTab(tabName) {
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));

            event.target.classList.add('active');
            document.getElementById(tabName).classList.add('active');

            if (tabName === 'test') {
                updateTestStates();
            }
        }

        // Populate GPIO checkboxes for settings
        function populateGPIOCheckboxes() {
            const containers = ['forward-gpios', 'backward-gpios', 'left-gpios', 'right-gpios'];

            containers.forEach(containerId => {
                const container = document.getElementById(containerId);
                container.innerHTML = '';

                gpioPins.forEach(pin => {
                    const label = document.createElement('label');
                    label.className = 'gpio-checkbox';
                    label.innerHTML = `
                        <input type="checkbox" value="${pin}" onchange="updateCheckboxStyle(this)">
                        <span>GPIO ${pin}</span>
                    `;
                    container.appendChild(label);
                });
            });
        }

        // Update checkbox style when selected
        function updateCheckboxStyle(checkbox) {
            const label = checkbox.closest('.gpio-checkbox');
            if (checkbox.checked) {
                label.classList.add('selected');
            } else {
                label.classList.remove('selected');
            }
        }

        // Populate test GPIO grid
        function populateTestGrid() {
            const grid = document.getElementById('gpioTestGrid');
            grid.innerHTML = '';

            gpioPins.forEach(pin => {
                const card = document.createElement('div');
                card.className = 'gpio-test-card';
                card.id = `test-card-${pin}`;
                card.innerHTML = `
                    <div class="gpio-test-header">
                        <span class="gpio-test-number">GPIO ${pin}</span>
                        <span class="gpio-test-badge badge-off" id="test-badge-${pin}">OFF</span>
                    </div>
                    <div class="gpio-test-toggle">
                        <span>Toggle:</span>
                        <label class="toggle-switch">
                            <input type="checkbox" id="test-gpio-${pin}" onchange="toggleTestGPIO(${pin})">
                            <span class="toggle-slider"></span>
                        </label>
                    </div>
                `;
                grid.appendChild(card);
            });
        }

        // Load current settings
        async function loadSettings() {
            try {
                const response = await fetch('/api/settings');
                const data = await response.json();
                currentConfig = data.config;

                // Update settings checkboxes
                ['forward', 'backward', 'left', 'right'].forEach(direction => {
                    const container = document.getElementById(`${direction}-gpios`);
                    const gpios = currentConfig[`${direction}_gpios`] || [];

                    container.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
                        checkbox.checked = gpios.includes(parseInt(checkbox.value));
                        updateCheckboxStyle(checkbox);
                    });
                });

                // Update current config display
                updateConfigDisplay();
                updateButtonStates();
            } catch (error) {
                console.error('Error loading settings:', error);
            }
        }

        // Update config display
        function updateConfigDisplay() {
            const formatGPIOs = (gpios) => {
                if (!gpios || gpios.length === 0) return 'Not Set';
                return gpios.map(g => `GPIO ${g}`).join(', ');
            };

            document.getElementById('config-forward').textContent = formatGPIOs(currentConfig.forward_gpios);
            document.getElementById('config-backward').textContent = formatGPIOs(currentConfig.backward_gpios);
            document.getElementById('config-left').textContent = formatGPIOs(currentConfig.left_gpios);
            document.getElementById('config-right').textContent = formatGPIOs(currentConfig.right_gpios);
        }

        // Update button states based on configuration
        function updateButtonStates() {
            document.getElementById('btn-forward').disabled = !currentConfig.forward_gpios || currentConfig.forward_gpios.length === 0;
            document.getElementById('btn-backward').disabled = !currentConfig.backward_gpios || currentConfig.backward_gpios.length === 0;
            document.getElementById('btn-left').disabled = !currentConfig.left_gpios || currentConfig.left_gpios.length === 0;
            document.getElementById('btn-right').disabled = !currentConfig.right_gpios || currentConfig.right_gpios.length === 0;
        }

        // Save settings
        async function saveSettings() {
            const getSelectedGPIOs = (containerId) => {
                const container = document.getElementById(containerId);
                const checkboxes = container.querySelectorAll('input[type="checkbox"]:checked');
                return Array.from(checkboxes).map(cb => parseInt(cb.value));
            };

            const config = {
                forward_gpios: getSelectedGPIOs('forward-gpios'),
                backward_gpios: getSelectedGPIOs('backward-gpios'),
                left_gpios: getSelectedGPIOs('left-gpios'),
                right_gpios: getSelectedGPIOs('right-gpios')
            };

            try {
                const response = await fetch('/api/settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(config)
                });

                const data = await response.json();

                if (data.success) {
                    alert('Settings saved successfully!');
                    await loadSettings();
                    switchTab('controller');
                } else {
                    alert('Error saving settings: ' + data.error);
                }
            } catch (error) {
                console.error('Error saving settings:', error);
                alert('Error saving settings');
            }
        }

        // Activate motion
        async function activateMotion(direction) {
            try {
                const response = await fetch('/api/motion/activate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ direction: direction })
                });

                const data = await response.json();

                if (data.success) {
                    document.getElementById('motion-status').classList.remove('inactive');
                    document.getElementById('motion-status-text').textContent =
                        `Motion Active: ${direction.toUpperCase()}`;
                }
            } catch (error) {
                console.error('Error activating motion:', error);
            }
        }

        // Stop all motion
        async function stopMotion() {
            try {
                const response = await fetch('/api/motion/stop', {
                    method: 'POST'
                });

                const data = await response.json();

                if (data.success) {
                    document.getElementById('motion-status').classList.add('inactive');
                    document.getElementById('motion-status-text').textContent = 'Motion Stopped';
                }
            } catch (error) {
                console.error('Error stopping motion:', error);
            }
        }

        // Toggle test GPIO
        async function toggleTestGPIO(pin) {
            const checkbox = document.getElementById(`test-gpio-${pin}`);
            const state = checkbox.checked;

            try {
                const response = await fetch('/api/test/gpio', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ pin: pin, state: state })
                });

                const data = await response.json();

                if (data.success) {
                    updateTestCard(pin, state);
                } else {
                    checkbox.checked = !state;
                    alert('Error toggling GPIO: ' + data.error);
                }
            } catch (error) {
                console.error('Error toggling test GPIO:', error);
                checkbox.checked = !state;
            }
        }

        // Update test card appearance
        function updateTestCard(pin, state) {
            const card = document.getElementById(`test-card-${pin}`);
            const badge = document.getElementById(`test-badge-${pin}`);

            if (state) {
                card.classList.add('active');
                badge.textContent = 'ON';
                badge.className = 'gpio-test-badge badge-on';
            } else {
                card.classList.remove('active');
                badge.textContent = 'OFF';
                badge.className = 'gpio-test-badge badge-off';
            }
        }

        // Test all GPIOs
        async function testAllGPIOs(state) {
            try {
                const response = await fetch('/api/test/all', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ state: state })
                });

                const data = await response.json();

                if (data.success) {
                    gpioPins.forEach(pin => {
                        const checkbox = document.getElementById(`test-gpio-${pin}`);
                        if (checkbox && !checkbox.disabled) {
                            checkbox.checked = state;
                            updateTestCard(pin, state);
                        }
                    });
                }
            } catch (error) {
                console.error('Error testing all GPIOs:', error);
            }
        }

        // Update test states from server
        async function updateTestStates() {
            try {
                const response = await fetch('/api/test/states');
                const data = await response.json();

                Object.entries(data.states).forEach(([pin, state]) => {
                    const checkbox = document.getElementById(`test-gpio-${pin}`);
                    if (checkbox) {
                        if (state === null) {
                            checkbox.disabled = true;
                            const badge = document.getElementById(`test-badge-${pin}`);
                            badge.textContent = 'ERROR';
                            badge.className = 'gpio-test-badge badge-error';
                        } else {
                            checkbox.checked = state;
                            updateTestCard(parseInt(pin), state);
                        }
                    }
                });
            } catch (error) {
                console.error('Error fetching test states:', error);
            }
        }

        // Line Follower Functions
        let lfStatusInterval = null;

        async function toggleLineFollower() {
            const toggle = document.getElementById('lf-toggle');
            const status = document.getElementById('lf-status');
            const info = document.getElementById('lf-info');

            try {
                const response = await fetch('/api/linefollower/toggle', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ active: toggle.checked })
                });

                const data = await response.json();

                if (data.success) {
                    if (data.active) {
                        status.textContent = 'Status: Active';
                        status.style.color = '#10b981';
                        info.style.display = 'block';
                        startStatusPolling();
                    } else {
                        status.textContent = 'Status: Inactive';
                        status.style.color = '#6b7280';
                        info.style.display = 'none';
                        stopStatusPolling();
                    }
                } else {
                    toggle.checked = !toggle.checked;
                    alert('Error: ' + data.error);
                }
            } catch (error) {
                console.error('Error toggling line follower:', error);
                toggle.checked = !toggle.checked;
            }
        }

        async function updateLineFollowerStatus() {
            try {
                const response = await fetch('/api/linefollower/status');
                const data = await response.json();

                if (data.active) {
                    document.getElementById('lf-zone').textContent = data.zone || '-';
                    document.getElementById('lf-direction').textContent = data.direction || '-';

                    const intensity = Math.min(100, Math.max(0, data.intensity || 0));
                    document.getElementById('lf-intensity-bar').style.width = intensity + '%';
                }
            } catch (error) {
                console.error('Error updating line follower status:', error);
            }
        }

        function startStatusPolling() {
            if (lfStatusInterval) clearInterval(lfStatusInterval);
            lfStatusInterval = setInterval(updateLineFollowerStatus, 500);
        }

        function stopStatusPolling() {
            if (lfStatusInterval) {
                clearInterval(lfStatusInterval);
                lfStatusInterval = null;
            }
        }

        // Prevent touch scrolling on buttons
        document.addEventListener('touchmove', function(e) {
            if (e.target.classList.contains('dpad-btn')) {
                e.preventDefault();
            }
        }, { passive: false });

        // Initialize
        populateGPIOCheckboxes();
        populateTestGrid();
        loadSettings();
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, gpio_pins=GPIO_PINS)

@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get current motion configuration"""
    return jsonify({'config': motion_config})

@app.route('/api/settings', methods=['POST'])
def update_settings():
    """Update motion configuration"""
    global motion_config
    try:
        data = request.json
        motion_config = {
            'forward_gpios': data.get('forward_gpios', []),
            'backward_gpios': data.get('backward_gpios', []),
            'left_gpios': data.get('left_gpios', []),
            'right_gpios': data.get('right_gpios', [])
        }
        save_settings()
        return jsonify({'success': True, 'config': motion_config})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/motion/activate', methods=['POST'])
def activate_motion():
    """Activate motion in specified direction"""
    try:
        data = request.json
        direction = data.get('direction')

        # Stop all GPIOs first
        stop_all_gpios()

        # Get the GPIOs for this direction
        gpio_key = f'{direction}_gpios'
        gpio_pins = motion_config.get(gpio_key, [])

        if not gpio_pins:
            return jsonify({'success': False, 'error': f'{direction} GPIOs not configured'})

        # Activate all GPIOs for this direction
        with gpio_lock:
            for gpio_pin in gpio_pins:
                gpio_output(gpio_pin, True)

        return jsonify({'success': True, 'direction': direction, 'gpios': gpio_pins})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/motion/stop', methods=['POST'])
def stop_motion_route():
    """Stop all motion"""
    try:
        stop_all_gpios()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/test/gpio', methods=['POST'])
def test_gpio():
    """Toggle individual GPIO for testing"""
    try:
        data = request.json
        pin = data.get('pin')
        state = data.get('state')

        if pin not in GPIO_PINS:
            return jsonify({'success': False, 'error': 'Invalid GPIO pin'})

        with gpio_lock:
            gpio_output(pin, state)
            gpio_test_states[pin] = state

        return jsonify({'success': True, 'pin': pin, 'state': state})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/test/all', methods=['POST'])
def test_all_gpios():
    """Set all test GPIOs to same state"""
    try:
        data = request.json
        state = data.get('state')

        with gpio_lock:
            for pin in GPIO_PINS:
                if gpio_test_states.get(pin) is not None:
                    gpio_output(pin, state)
                    gpio_test_states[pin] = state

        return jsonify({'success': True, 'state': state})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/test/states', methods=['GET'])
def get_test_states():
    """Get current test GPIO states"""
    with gpio_lock:
        return jsonify({'states': gpio_test_states})

def generate_camera_stream():
    """Generate camera stream frames"""
    try:
        # Start rpicam-vid for streaming
        process = subprocess.Popen(
            ['rpicam-vid', '-t', '0', '--width', '640', '--height', '480',
             '--framerate', '15', '--codec', 'mjpeg', '-o', '-'],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=10**8
        )

        while True:
            # Read JPEG frame
            frame_size = process.stdout.read(4)
            if len(frame_size) < 4:
                break

            # For MJPEG stream, we need to find JPEG boundaries
            chunk = process.stdout.read(1024 * 64)  # Read 64KB chunks
            if not chunk:
                break

            # Look for JPEG start marker (FFD8) and end marker (FFD9)
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + chunk + b'\r\n')
    except Exception as e:
        print(f"Camera stream error: {e}")
    finally:
        if process:
            process.terminate()

def generate_simple_stream():
    """Generate stream from individual captured frames"""
    error_frame = None

    while True:
        # Check if line follower is active
        if line_follower_active:
            # Don't compete with line follower, send message frame
            if not error_frame:
                # Create a simple message image
                from PIL import Image, ImageDraw, ImageFont
                img = Image.new('RGB', (640, 480), color=(50, 50, 70))
                d = ImageDraw.Draw(img)
                d.text((200, 230), "Line Follower Active", fill=(255, 255, 255))
                d.text((180, 250), "Camera unavailable", fill=(200, 200, 200))

                buffer = io.BytesIO()
                img.save(buffer, format='JPEG')
                error_frame = buffer.getvalue()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + error_frame + b'\r\n')
            sleep(1)  # Update slowly
            continue

        # Try to acquire camera lock
        if camera_lock.acquire(blocking=False):
            try:
                # Capture a single frame
                result = subprocess.run(
                    ['rpicam-still', '-o', '-', '--width', '640', '--height', '480',
                     '--timeout', '100', '--nopreview'],
                    capture_output=True,
                    timeout=1.5
                )

                if result.returncode == 0 and result.stdout:
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + result.stdout + b'\r\n')
                    sleep(0.2)  # ~5 FPS
            except subprocess.TimeoutExpired:
                print("Camera stream timeout")
                sleep(0.5)
            except Exception as e:
                print(f"Frame capture error: {e}")
                sleep(0.5)
            finally:
                camera_lock.release()
        else:
            # Camera busy, wait and retry
            sleep(0.3)

@app.route('/camera/stream')
def camera_stream():
    """Video streaming route"""
    return Response(generate_simple_stream(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

# Line Follower Processing
line_follower_status = {
    'zone': 'Center',
    'direction': 'Stop',
    'intensity': 0
}

def process_frame_for_line():
    """SIMPLIFIED: Process camera frame to detect darkest region"""
    global last_camera_error

    # Try to acquire camera lock with timeout
    if not camera_lock.acquire(blocking=False):
        # Camera is busy, skip this frame
        return None

    try:
        # Capture SMALL frame for speed (160x120)
        result = subprocess.run(
            ['rpicam-still', '-o', '-', '--width', '160', '--height', '120',
             '--timeout', '50', '--nopreview'],
            capture_output=True,
            timeout=1.0
        )

        if result.returncode != 0 or not result.stdout:
            return None

        # Load image and convert to grayscale immediately
        img = Image.open(io.BytesIO(result.stdout)).convert('L')  # Grayscale
        img_array = np.array(img)

        # Look at bottom 2/3 of image for line
        height, width = img_array.shape
        bottom_section = img_array[height//3:, :]

        # Divide into 3 simple zones
        zone_width = width // 3
        left_zone = bottom_section[:, 0:zone_width]
        center_zone = bottom_section[:, zone_width:2*zone_width]
        right_zone = bottom_section[:, 2*zone_width:]

        # SIMPLE: Just find which zone is darkest (lowest average brightness)
        left_avg = np.mean(left_zone)
        center_avg = np.mean(center_zone)
        right_avg = np.mean(right_zone)

        # Find darkest zone
        min_brightness = min(left_avg, center_avg, right_avg)

        # Calculate how dark it is (0-100, higher = darker)
        intensity = int((255 - min_brightness) / 255 * 100)

        # Determine steering
        if left_avg == min_brightness:
            zone = 'Left'
            steer_direction = 'left'
        elif right_avg == min_brightness:
            zone = 'Right'
            steer_direction = 'right'
        else:
            zone = 'Center'
            steer_direction = 'center'

        return {
            'zone': zone,
            'steer_direction': steer_direction,
            'intensity': intensity,
            'values': {
                'left': int(left_avg),
                'center': int(center_avg),
                'right': int(right_avg)
            }
        }
    except subprocess.TimeoutExpired:
        last_camera_error = "Camera timeout"
        return None
    except Exception as e:
        last_camera_error = str(e)
        print(f"Error processing frame: {e}")
        return None
    finally:
        camera_lock.release()

def line_follower_loop():
    """Main line follower processing loop"""
    global line_follower_active, line_follower_status

    while True:
        with line_follower_lock:
            if not line_follower_active:
                break

        # Process frame
        result = process_frame_for_line()

        if result:
            steer_direction = result['steer_direction']
            intensity = result['intensity']

            print(f"LF: Zone={result['zone']}, Intensity={intensity}, Steer={steer_direction}")

            # Update status display
            line_follower_status = {
                'zone': result['zone'],
                'direction': f'FORWARD + {steer_direction.upper()}',
                'intensity': intensity
            }

            # Control motors based on detection
            # Only move if intensity is high enough (line detected)
            if intensity > 10:  # Very low threshold - any darkness detected
                with gpio_lock:
                    # Stop all first
                    stop_all_gpios()

                    # ALWAYS activate FORWARD motors
                    forward_pins = motion_config.get('forward_gpios', [])
                    print(f"LF: Activating FORWARD pins: {forward_pins}")
                    for gpio_pin in forward_pins:
                        try:
                            gpio_output(gpio_pin, True)
                            print(f"LF: GPIO {gpio_pin} set HIGH")
                        except Exception as e:
                            print(f"LF: Error setting GPIO {gpio_pin}: {e}")

                    # Add steering based on where dominant color is
                    if steer_direction == 'left':
                        # Steer left while moving forward
                        left_pins = motion_config.get('left_gpios', [])
                        for gpio_pin in left_pins:
                            try:
                                gpio_output(gpio_pin, True)
                            except:
                                pass
                        line_follower_status['direction'] = 'FORWARD + LEFT'

                    elif steer_direction == 'right':
                        # Steer right while moving forward
                        right_pins = motion_config.get('right_gpios', [])
                        for gpio_pin in right_pins:
                            try:
                                gpio_output(gpio_pin, True)
                            except:
                                pass
                        line_follower_status['direction'] = 'FORWARD + RIGHT'

                    else:
                        # Go straight (only forward motors)
                        line_follower_status['direction'] = 'FORWARD STRAIGHT'
            else:
                # No clear line detected, stop all motors
                stop_all_gpios()
                line_follower_status['direction'] = 'STOP - NO LINE'

        sleep(0.2)  # Process at ~5 Hz (reduced load)

    # Clean up when stopped
    stop_all_gpios()
    print("Line follower stopped")

@app.route('/api/linefollower/toggle', methods=['POST'])
def toggle_line_follower():
    """Toggle line follower mode on/off"""
    global line_follower_active, line_follower_thread

    try:
        data = request.json
        active = data.get('active', False)

        with line_follower_lock:
            if active and not line_follower_active:
                # Start line follower
                line_follower_active = True
                line_follower_thread = threading.Thread(target=line_follower_loop, daemon=True)
                line_follower_thread.start()
                print("Line follower started")

            elif not active and line_follower_active:
                # Stop line follower
                line_follower_active = False
                if line_follower_thread:
                    line_follower_thread.join(timeout=2)
                stop_all_gpios()
                print("Line follower stopped")

        return jsonify({'success': True, 'active': line_follower_active})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/linefollower/status', methods=['GET'])
def get_line_follower_status():
    """Get current line follower status"""
    return jsonify({
        'active': line_follower_active,
        'zone': line_follower_status.get('zone', '-'),
        'direction': line_follower_status.get('direction', '-'),
        'intensity': line_follower_status.get('intensity', 0)
    })

if __name__ == '__main__':
    try:
        print("Starting Robot Motion Controller Server...")
        print("Access the web interface at: http://localhost:5000")
        print("Press Ctrl+C to stop")
        # Enable threading to prevent blocking on camera operations
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    except KeyboardInterrupt:
        print("\nShutting down...")
        stop_all_gpios()
