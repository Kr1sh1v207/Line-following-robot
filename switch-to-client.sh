#!/bin/bash
# Script to switch Raspberry Pi to WiFi Client mode

echo "Switching to WiFi Client mode..."

# Disconnect AP
nmcli connection down KrishivRover-AP 2>/dev/null

# Wait a moment
sleep 2

# NetworkManager will automatically try to connect to known networks
# Or you can manually specify which network to connect to
if [ -n "$1" ]; then
    echo "Connecting to: $1"
    nmcli device wifi connect "$1"
else
    echo "Scanning for known networks..."
    nmcli connection up "Lusture 2" 2>/dev/null || {
        echo "Searching for available networks..."
        nmcli device wifi rescan
        sleep 2
        nmcli device wifi list
    }
fi

# Check connection status
sleep 3
if nmcli device status | grep wlan0 | grep -q connected; then
    echo "✓ Connected to WiFi network"
    ip addr show wlan0 | grep "inet "
else
    echo "⚠ Not connected to any network"
    echo "Available networks:"
    nmcli device wifi list
fi
