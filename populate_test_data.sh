#!/bin/bash

# Test data population script for Network Topology Explorer
# This script will add various test devices and connections to your network

API_URL="http://localhost:8000/api/v1"

echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║                                                                              ║"
echo "║          🧪 Network Topology Explorer - Test Data Population 🧪              ║"
echo "║                                                                              ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo ""
echo "📡 Adding test devices to your network..."
echo ""

# Array to store device IDs
declare -A DEVICE_IDS

# Function to add a device and store its ID
add_device() {
    local hostname=$1
    local ip=$2
    local type=$3
    local vendor=$4
    local model=$5
    local location=$6
    
    echo "➕ Adding: $hostname ($ip) - $type"
    
    response=$(curl -s -X POST "$API_URL/devices/" \
        -H "Content-Type: application/json" \
        -d "{
            \"hostname\": \"$hostname\",
            \"ip_address\": \"$ip\",
            \"device_type\": \"$type\",
            \"vendor\": \"$vendor\",
            \"model\": \"$model\",
            \"location\": \"$location\",
            \"status\": \"online\"
        }")
    
    device_id=$(echo "$response" | jq -r '.id' 2>/dev/null)
    
    if [ ! -z "$device_id" ] && [ "$device_id" != "null" ]; then
        DEVICE_IDS[$hostname]=$device_id
        echo "   ✓ Created with ID: $device_id"
    else
        echo "   ⚠ Warning: Could not extract device ID"
        echo "   Response: $response"
    fi
    echo ""
}

# Function to add a connection
add_connection() {
    local source_host=$1
    local target_host=$2
    local conn_type=$3
    
    source_id=${DEVICE_IDS[$source_host]}
    target_id=${DEVICE_IDS[$target_host]}
    
    if [ -z "$source_id" ] || [ -z "$target_id" ]; then
        echo "   ⚠ Skipping connection: $source_host -> $target_host (device not found)"
        return
    fi
    
    echo "🔗 Connecting: $source_host -> $target_host ($conn_type)"
    
    curl -s -X POST "$API_URL/connections/" \
        -H "Content-Type: application/json" \
        -d "{
            \"source_device_id\": \"$source_id\",
            \"target_device_id\": \"$target_id\",
            \"connection_type\": \"$conn_type\",
            \"status\": \"active\",
            \"bandwidth\": 10000
        }" > /dev/null
    
    echo "   ✓ Connection created"
    echo ""
}

echo "════════════════════════════════════════════════════════════════════════════════"
echo "📦 STEP 1: Adding Core Network Devices"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Core Routers
add_device "core-router-01" "10.0.0.1" "router" "Cisco" "ASR9000" "Data Center A - Core"
add_device "core-router-02" "10.0.0.2" "router" "Cisco" "ASR9000" "Data Center A - Core"
add_device "edge-router-01" "10.0.1.1" "router" "Juniper" "MX480" "Data Center A - Edge"
add_device "edge-router-02" "10.0.1.2" "router" "Juniper" "MX480" "Data Center B - Edge"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔌 STEP 2: Adding Distribution Switches"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Distribution Switches
add_device "dist-switch-01" "10.0.10.1" "switch" "Cisco" "Catalyst 9500" "Building A - Floor 1"
add_device "dist-switch-02" "10.0.10.2" "switch" "Cisco" "Catalyst 9500" "Building A - Floor 2"
add_device "dist-switch-03" "10.0.10.3" "switch" "Arista" "7050X" "Building B - Floor 1"
add_device "dist-switch-04" "10.0.10.4" "switch" "Arista" "7050X" "Building B - Floor 2"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔐 STEP 3: Adding Security Devices"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Firewalls
add_device "firewall-01" "10.0.2.1" "firewall" "Palo Alto" "PA-5220" "Data Center A - Perimeter"
add_device "firewall-02" "10.0.2.2" "firewall" "Palo Alto" "PA-5220" "Data Center B - Perimeter"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🖥️  STEP 4: Adding Servers"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Servers
add_device "web-server-01" "10.0.100.10" "server" "Dell" "PowerEdge R740" "Data Center A - Rack 1"
add_device "db-server-01" "10.0.100.20" "server" "Dell" "PowerEdge R740" "Data Center A - Rack 2"
add_device "app-server-01" "10.0.100.30" "server" "HP" "ProLiant DL380" "Data Center A - Rack 3"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "📡 STEP 5: Adding Access Points"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Access Points
add_device "ap-floor1-01" "10.0.50.11" "ap" "Ubiquiti" "UniFi AP-AC-PRO" "Building A - Floor 1"
add_device "ap-floor1-02" "10.0.50.12" "ap" "Ubiquiti" "UniFi AP-AC-PRO" "Building A - Floor 1"
add_device "ap-floor2-01" "10.0.50.21" "ap" "Cisco" "Aironet 3800" "Building A - Floor 2"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔗 STEP 6: Creating Network Connections"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Core network connections
add_connection "core-router-01" "core-router-02" "fiber"
add_connection "core-router-01" "edge-router-01" "fiber"
add_connection "core-router-02" "edge-router-02" "fiber"

# Firewall connections
add_connection "edge-router-01" "firewall-01" "fiber"
add_connection "edge-router-02" "firewall-02" "fiber"

# Distribution layer connections
add_connection "core-router-01" "dist-switch-01" "fiber"
add_connection "core-router-01" "dist-switch-02" "fiber"
add_connection "core-router-02" "dist-switch-03" "fiber"
add_connection "core-router-02" "dist-switch-04" "fiber"

# Server connections
add_connection "dist-switch-01" "web-server-01" "ethernet"
add_connection "dist-switch-01" "db-server-01" "ethernet"
add_connection "dist-switch-02" "app-server-01" "ethernet"

# Access point connections
add_connection "dist-switch-01" "ap-floor1-01" "ethernet"
add_connection "dist-switch-01" "ap-floor1-02" "ethernet"
add_connection "dist-switch-02" "ap-floor2-01" "ethernet"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "✅ TEST DATA POPULATION COMPLETE!"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "📊 Summary:"
echo "   • Total Devices: ${#DEVICE_IDS[@]}"
echo "   • Routers: 4"
echo "   • Switches: 4"
echo "   • Firewalls: 2"
echo "   • Servers: 3"
echo "   • Access Points: 3"
echo "   • Connections: 13"
echo ""
echo "🌐 Now open your browser and check:"
echo ""
echo "   Frontend:  http://localhost:3000"
echo "   Dashboard: See device statistics and charts"
echo "   Devices:   View all 16 test devices"
echo "   Topology:  See the complete network map"
echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
