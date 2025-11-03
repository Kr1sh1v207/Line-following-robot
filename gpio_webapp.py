#!/usr/bin/env python3
"""
GPIO Web Control Application
A Flask web application to control Raspberry Pi GPIO pins and camera
"""

from flask import Flask, render_template_string, jsonify, request, send_from_directory
import RPi.GPIO as GPIO
import threading
import subprocess
import os
from datetime import datetime

app = Flask(__name__)

# Camera configuration
PHOTOS_DIR = '/home/pi/Pictures/camera_photos'
os.makedirs(PHOTOS_DIR, exist_ok=True)

# GPIO configuration
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# All user-accessible GPIO pins
GPIO_PINS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]

# Store GPIO states
gpio_states = {}

# Lock for thread safety
gpio_lock = threading.Lock()

# Initialize all pins as outputs set to LOW
def init_gpios():
    with gpio_lock:
        for pin in GPIO_PINS:
            try:
                GPIO.setup(pin, GPIO.OUT)
                GPIO.output(pin, GPIO.LOW)
                gpio_states[pin] = False
            except Exception as e:
                print(f"Warning: Could not initialize GPIO {pin}: {e}")
                gpio_states[pin] = None

init_gpios()

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Raspberry Pi Control Center</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
        }

        h1 {
            color: white;
            text-align: center;
            margin-bottom: 20px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }

        .tabs {
            display: flex;
            justify-content: center;
            gap: 10px;
            margin-bottom: 30px;
        }

        .tab-button {
            padding: 12px 30px;
            font-size: 16px;
            font-weight: bold;
            border: none;
            border-radius: 8px 8px 0 0;
            cursor: pointer;
            background-color: rgba(255,255,255,0.3);
            color: white;
            transition: all 0.3s;
        }

        .tab-button:hover {
            background-color: rgba(255,255,255,0.5);
        }

        .tab-button.active {
            background-color: white;
            color: #667eea;
        }

        .tab-content {
            display: none;
        }

        .tab-content.active {
            display: block;
        }

        .controls {
            display: flex;
            justify-content: center;
            gap: 15px;
            margin-bottom: 30px;
        }

        .control-btn {
            padding: 12px 24px;
            font-size: 16px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: bold;
            transition: all 0.3s;
            box-shadow: 0 4px 6px rgba(0,0,0,0.2);
        }

        .control-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 8px rgba(0,0,0,0.3);
        }

        .all-on {
            background-color: #10b981;
            color: white;
        }

        .all-off {
            background-color: #ef4444;
            color: white;
        }

        .gpio-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }

        .gpio-card {
            background: white;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 8px 16px rgba(0,0,0,0.2);
            transition: all 0.3s;
        }

        .gpio-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 12px 24px rgba(0,0,0,0.3);
        }

        .gpio-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }

        .gpio-number {
            font-size: 1.5em;
            font-weight: bold;
            color: #667eea;
        }

        .gpio-status {
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
        }

        .status-on {
            background-color: #10b981;
            color: white;
        }

        .status-off {
            background-color: #6b7280;
            color: white;
        }

        .status-error {
            background-color: #ef4444;
            color: white;
        }

        .switch-container {
            display: flex;
            align-items: center;
            justify-content: space-between;
        }

        .switch-label {
            font-weight: 500;
            color: #374151;
        }

        .switch {
            position: relative;
            display: inline-block;
            width: 60px;
            height: 34px;
        }

        .switch input {
            opacity: 0;
            width: 0;
            height: 0;
        }

        .slider {
            position: absolute;
            cursor: pointer;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-color: #ccc;
            transition: 0.4s;
            border-radius: 34px;
        }

        .slider:before {
            position: absolute;
            content: "";
            height: 26px;
            width: 26px;
            left: 4px;
            bottom: 4px;
            background-color: white;
            transition: 0.4s;
            border-radius: 50%;
        }

        input:checked + .slider {
            background-color: #10b981;
        }

        input:checked + .slider:before {
            transform: translateX(26px);
        }

        input:disabled + .slider {
            background-color: #ef4444;
            cursor: not-allowed;
        }

        /* Photos Tab Styles */
        .photo-controls {
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 30px;
            box-shadow: 0 8px 16px rgba(0,0,0,0.2);
            text-align: center;
        }

        .capture-btn {
            padding: 15px 40px;
            font-size: 18px;
            font-weight: bold;
            background-color: #10b981;
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s;
            box-shadow: 0 4px 6px rgba(0,0,0,0.2);
        }

        .capture-btn:hover {
            background-color: #059669;
            transform: translateY(-2px);
            box-shadow: 0 6px 8px rgba(0,0,0,0.3);
        }

        .capture-btn:disabled {
            background-color: #9ca3af;
            cursor: not-allowed;
            transform: none;
        }

        .photo-gallery {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 20px;
        }

        .photo-item {
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 8px 16px rgba(0,0,0,0.2);
            transition: all 0.3s;
        }

        .photo-item:hover {
            transform: translateY(-4px);
            box-shadow: 0 12px 24px rgba(0,0,0,0.3);
        }

        .photo-item img {
            width: 100%;
            height: 200px;
            object-fit: cover;
        }

        .photo-info {
            padding: 15px;
        }

        .photo-name {
            font-weight: bold;
            color: #374151;
            margin-bottom: 5px;
        }

        .photo-time {
            font-size: 0.85em;
            color: #6b7280;
        }

        .loading {
            text-align: center;
            color: white;
            font-size: 1.2em;
            padding: 20px;
        }

        .footer {
            text-align: center;
            color: white;
            margin-top: 30px;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Raspberry Pi Control Center</h1>

        <div class="tabs">
            <button class="tab-button active" onclick="switchTab('gpio')">GPIO Control</button>
            <button class="tab-button" onclick="switchTab('photos')">Photos</button>
        </div>

        <!-- GPIO Tab Content -->
        <div id="gpio-tab" class="tab-content active">
            <div class="controls">
                <button class="control-btn all-on" onclick="setAllGPIOs(true)">Turn All ON</button>
                <button class="control-btn all-off" onclick="setAllGPIOs(false)">Turn All OFF</button>
            </div>
            <div class="gpio-grid" id="gpioGrid"></div>
        </div>

        <!-- Photos Tab Content -->
        <div id="photos-tab" class="tab-content">
            <div class="photo-controls">
                <h2 style="margin-bottom: 15px; color: #374151;">Camera Controls</h2>
                <button class="capture-btn" id="captureBtn" onclick="capturePhoto()">Capture Photo</button>
                <p id="captureStatus" style="margin-top: 10px; color: #6b7280;"></p>
            </div>
            <div class="photo-gallery" id="photoGallery"></div>
        </div>

        <div class="footer">
            <p>Raspberry Pi Control Center</p>
        </div>
    </div>

    <script>
        const gpioPins = {{ gpio_pins | tojson }};

        // Create GPIO cards
        function createGPIOCards() {
            const grid = document.getElementById('gpioGrid');
            grid.innerHTML = '';

            gpioPins.forEach(pin => {
                const card = document.createElement('div');
                card.className = 'gpio-card';
                card.innerHTML = `
                    <div class="gpio-header">
                        <span class="gpio-number">GPIO ${pin}</span>
                        <span class="gpio-status status-off" id="status-${pin}">OFF</span>
                    </div>
                    <div class="switch-container">
                        <span class="switch-label">Control:</span>
                        <label class="switch">
                            <input type="checkbox" id="gpio-${pin}" onchange="toggleGPIO(${pin})">
                            <span class="slider"></span>
                        </label>
                    </div>
                `;
                grid.appendChild(card);
            });
        }

        // Toggle individual GPIO
        async function toggleGPIO(pin) {
            const checkbox = document.getElementById(`gpio-${pin}`);
            const status = document.getElementById(`status-${pin}`);
            const state = checkbox.checked;

            try {
                const response = await fetch('/gpio/set', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ pin: pin, state: state })
                });

                const data = await response.json();

                if (data.success) {
                    status.textContent = state ? 'ON' : 'OFF';
                    status.className = `gpio-status ${state ? 'status-on' : 'status-off'}`;
                } else {
                    status.textContent = 'ERROR';
                    status.className = 'gpio-status status-error';
                    checkbox.disabled = true;
                }
            } catch (error) {
                console.error('Error toggling GPIO:', error);
                status.textContent = 'ERROR';
                status.className = 'gpio-status status-error';
            }
        }

        // Set all GPIOs
        async function setAllGPIOs(state) {
            try {
                const response = await fetch('/gpio/set-all', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ state: state })
                });

                const data = await response.json();

                if (data.success) {
                    gpioPins.forEach(pin => {
                        const checkbox = document.getElementById(`gpio-${pin}`);
                        const status = document.getElementById(`status-${pin}`);

                        if (checkbox && !checkbox.disabled) {
                            checkbox.checked = state;
                            status.textContent = state ? 'ON' : 'OFF';
                            status.className = `gpio-status ${state ? 'status-on' : 'status-off'}`;
                        }
                    });
                }
            } catch (error) {
                console.error('Error setting all GPIOs:', error);
            }
        }

        // Get current GPIO states
        async function updateStates() {
            try {
                const response = await fetch('/gpio/states');
                const data = await response.json();

                Object.entries(data.states).forEach(([pin, state]) => {
                    const checkbox = document.getElementById(`gpio-${pin}`);
                    const status = document.getElementById(`status-${pin}`);

                    if (checkbox && status) {
                        if (state === null) {
                            checkbox.disabled = true;
                            status.textContent = 'ERROR';
                            status.className = 'gpio-status status-error';
                        } else {
                            checkbox.checked = state;
                            status.textContent = state ? 'ON' : 'OFF';
                            status.className = `gpio-status ${state ? 'status-on' : 'status-off'}`;
                        }
                    }
                });
            } catch (error) {
                console.error('Error fetching GPIO states:', error);
            }
        }

        // Initialize GPIO
        createGPIOCards();
        updateStates();

        // Refresh states every 2 seconds
        setInterval(updateStates, 2000);

        // Tab switching
        function switchTab(tabName) {
            // Hide all tabs
            document.querySelectorAll('.tab-content').forEach(tab => {
                tab.classList.remove('active');
            });
            document.querySelectorAll('.tab-button').forEach(btn => {
                btn.classList.remove('active');
            });

            // Show selected tab
            document.getElementById(tabName + '-tab').classList.add('active');
            event.target.classList.add('active');

            // Load photos if switching to photos tab
            if (tabName === 'photos') {
                loadPhotos();
            }
        }

        // Photo capture
        async function capturePhoto() {
            const btn = document.getElementById('captureBtn');
            const status = document.getElementById('captureStatus');

            btn.disabled = true;
            status.textContent = 'Capturing photo...';
            status.style.color = '#667eea';

            try {
                const response = await fetch('/camera/capture', {
                    method: 'POST'
                });

                const data = await response.json();

                if (data.success) {
                    status.textContent = 'Photo captured successfully!';
                    status.style.color = '#10b981';
                    setTimeout(() => {
                        loadPhotos();
                        status.textContent = '';
                    }, 1500);
                } else {
                    status.textContent = 'Error: ' + (data.error || 'Unknown error');
                    status.style.color = '#ef4444';
                }
            } catch (error) {
                console.error('Error capturing photo:', error);
                status.textContent = 'Error capturing photo';
                status.style.color = '#ef4444';
            } finally {
                btn.disabled = false;
            }
        }

        // Load photos
        async function loadPhotos() {
            const gallery = document.getElementById('photoGallery');
            gallery.innerHTML = '<div class="loading">Loading photos...</div>';

            try {
                const response = await fetch('/camera/photos');
                const data = await response.json();

                if (data.success && data.photos.length > 0) {
                    gallery.innerHTML = '';
                    data.photos.forEach(photo => {
                        const photoItem = document.createElement('div');
                        photoItem.className = 'photo-item';
                        photoItem.innerHTML = `
                            <img src="/photos/${photo.filename}" alt="${photo.filename}">
                            <div class="photo-info">
                                <div class="photo-name">${photo.filename}</div>
                                <div class="photo-time">${photo.timestamp}</div>
                            </div>
                        `;
                        gallery.appendChild(photoItem);
                    });
                } else {
                    gallery.innerHTML = '<div class="loading">No photos yet. Capture your first photo!</div>';
                }
            } catch (error) {
                console.error('Error loading photos:', error);
                gallery.innerHTML = '<div class="loading">Error loading photos</div>';
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, gpio_pins=GPIO_PINS)

@app.route('/gpio/states', methods=['GET'])
def get_states():
    """Get current state of all GPIOs"""
    with gpio_lock:
        return jsonify({'states': gpio_states})

@app.route('/gpio/set', methods=['POST'])
def set_gpio():
    """Set individual GPIO state"""
    data = request.json
    pin = data.get('pin')
    state = data.get('state')

    if pin not in GPIO_PINS:
        return jsonify({'success': False, 'error': 'Invalid GPIO pin'})

    try:
        with gpio_lock:
            GPIO.output(pin, GPIO.HIGH if state else GPIO.LOW)
            gpio_states[pin] = state
        return jsonify({'success': True, 'pin': pin, 'state': state})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/gpio/set-all', methods=['POST'])
def set_all_gpios():
    """Set all GPIOs to the same state"""
    data = request.json
    state = data.get('state')

    results = []
    with gpio_lock:
        for pin in GPIO_PINS:
            if gpio_states.get(pin) is not None:
                try:
                    GPIO.output(pin, GPIO.HIGH if state else GPIO.LOW)
                    gpio_states[pin] = state
                    results.append({'pin': pin, 'success': True})
                except Exception as e:
                    results.append({'pin': pin, 'success': False, 'error': str(e)})

    return jsonify({'success': True, 'results': results})

@app.route('/gpio/cleanup', methods=['POST'])
def cleanup():
    """Cleanup GPIO on shutdown"""
    GPIO.cleanup()
    return jsonify({'success': True})

@app.route('/camera/capture', methods=['POST'])
def capture_photo():
    """Capture a photo with the Pi camera"""
    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'photo_{timestamp}.jpg'
        filepath = os.path.join(PHOTOS_DIR, filename)

        # Capture photo using rpicam-still
        result = subprocess.run(
            ['rpicam-still', '-o', filepath, '--width', '1920', '--height', '1080', '--timeout', '2000'],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode == 0 and os.path.exists(filepath):
            return jsonify({'success': True, 'filename': filename})
        else:
            return jsonify({'success': False, 'error': 'Camera capture failed'})
    except subprocess.TimeoutExpired:
        return jsonify({'success': False, 'error': 'Camera timeout'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/camera/photos', methods=['GET'])
def list_photos():
    """List all captured photos"""
    try:
        photos = []
        if os.path.exists(PHOTOS_DIR):
            for filename in sorted(os.listdir(PHOTOS_DIR), reverse=True):
                if filename.endswith('.jpg') or filename.endswith('.jpeg'):
                    filepath = os.path.join(PHOTOS_DIR, filename)
                    timestamp = datetime.fromtimestamp(os.path.getmtime(filepath))
                    photos.append({
                        'filename': filename,
                        'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S')
                    })
        return jsonify({'success': True, 'photos': photos})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e), 'photos': []})

@app.route('/photos/<filename>')
def serve_photo(filename):
    """Serve photo files"""
    return send_from_directory(PHOTOS_DIR, filename)

if __name__ == '__main__':
    try:
        print("Starting GPIO Web Control Server...")
        print("Access the web interface at: http://localhost:5000")
        print("Press Ctrl+C to stop")
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\nShutting down...")
        GPIO.cleanup()
