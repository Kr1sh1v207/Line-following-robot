#!/bin/bash
# Check current WiFi status and mode

echo "=== WiFi Status ==="
echo ""

# Check if in AP mode
if nmcli connection show --active | grep -q "KrishivRover-AP"; then
    echo "📡 MODE: Access Point (AP)"
    echo "  - SSID: KrishivRover"
    echo "  - Password: KrishivPi"
    echo "  - IP: $(ip -4 addr show wlan0 | grep inet | awk '{print $2}')"
    echo ""
    echo "Clients can connect to this network"
    echo ""

    # Show connected clients if any
    echo "Connected clients:"
    if [ -f /proc/net/arp ]; then
        arp -n | grep wlan0 | awk '{print "  - " $1 " (" $3 ")"}'
    fi
else
    # Check if connected to a network
    if nmcli device status | grep wlan0 | grep -q "connected"; then
        echo "📶 MODE: WiFi Client (Connected)"
        CURRENT_SSID=$(nmcli -t -f active,ssid dev wifi | grep '^yes' | cut -d: -f2)
        echo "  - Connected to: $CURRENT_SSID"
        echo "  - IP: $(ip -4 addr show wlan0 | grep inet | awk '{print $2}')"
        echo "  - Gateway: $(ip route | grep default | grep wlan0 | awk '{print $3}')"
    else
        echo "❌ MODE: WiFi Client (Disconnected)"
        echo "  - Not connected to any network"
        echo ""
        echo "Available networks:"
        nmcli device wifi list | head -5
    fi
fi

echo ""
echo "=== Quick Commands ==="
echo "  Switch to AP mode:     ./switch-to-ap.sh"
echo "  Switch to Client mode: ./switch-to-client.sh"
echo "  Check status:          ./wifi-status.sh"
