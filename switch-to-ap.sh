#!/bin/bash
# Script to switch Raspberry Pi to Access Point mode

echo "Switching to Access Point mode..."

# Disconnect all WiFi connections
nmcli connection down id "Lusture 2" 2>/dev/null
nmcli device disconnect wlan0 2>/dev/null

# Wait a moment
sleep 2

# Start the AP
nmcli connection up KrishivRover-AP

if [ $? -eq 0 ]; then
    echo "✓ Access Point 'KrishivRover' is now active"
    echo "  - SSID: KrishivRover"
    echo "  - Password: KrishivPi"
    echo "  - IP Address: 10.42.0.1"
    echo ""
    echo "Users can now connect to this network"
else
    echo "✗ Failed to start Access Point"
    exit 1
fi
