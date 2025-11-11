#!/bin/bash

# Device Connection Testing Script
# This script demonstrates how to connect to network devices and retrieve information

API_URL="http://localhost:8000/api/v1"

echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║                                                                              ║"
echo "║              🔌 Network Device Connection Test Suite 🔌                      ║"
echo "║                                                                              ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to test device connectivity
test_connectivity() {
    local device_id=$1
    local device_name=$2
    
    echo -e "${BLUE}Testing connectivity to $device_name...${NC}"
    
    response=$(curl -s "$API_URL/device-connection/$device_id/connectivity")
    reachable=$(echo "$response" | jq -r '.reachable')
    
    if [ "$reachable" = "true" ]; then
        response_time=$(echo "$response" | jq -r '.response_time')
        echo -e "${GREEN}✓ Device is reachable (${response_time}ms)${NC}"
        return 0
    else
        echo -e "${RED}✗ Device is not reachable${NC}"
        return 1
    fi
}

# Function to test SSH connection
test_ssh() {
    local device_id=$1
    local device_name=$2
    
    echo -e "${BLUE}Testing SSH connection to $device_name...${NC}"
    
    response=$(curl -s -X POST "$API_URL/device-connection/$device_id/ssh/connect")
    success=$(echo "$response" | jq -r '.success')
    
    if [ "$success" = "true" ]; then
        device_type=$(echo "$response" | jq -r '.device_type')
        echo -e "${GREEN}✓ SSH connection successful (Device type: $device_type)${NC}"
        return 0
    else
        error=$(echo "$response" | jq -r '.detail // .error')
        echo -e "${YELLOW}⚠ SSH connection failed: $error${NC}"
        return 1
    fi
}

# Function to execute commands
execute_commands() {
    local device_id=$1
    local device_name=$2
    
    echo -e "${BLUE}Executing commands on $device_name...${NC}"
    
    response=$(curl -s -X POST "$API_URL/device-connection/$device_id/ssh/execute" \
        -H "Content-Type: application/json" \
        -d '{
            "commands": ["show version", "show ip interface brief"]
        }')
    
    success=$(echo "$response" | jq -r '.success')
    
    if [ "$success" = "true" ]; then
        echo -e "${GREEN}✓ Commands executed successfully${NC}"
        echo ""
        echo -e "${BLUE}Results:${NC}"
        echo "$response" | jq -r '.results'
        return 0
    else
        error=$(echo "$response" | jq -r '.detail // .error')
        echo -e "${RED}✗ Command execution failed: $error${NC}"
        return 1
    fi
}

# Function to get device info
get_device_info() {
    local device_id=$1
    local device_name=$2
    
    echo -e "${BLUE}Getting detailed info for $device_name...${NC}"
    
    response=$(curl -s "$API_URL/device-connection/$device_id/info")
    success=$(echo "$response" | jq -r '.success')
    
    if [ "$success" = "true" ]; then
        echo -e "${GREEN}✓ Device info retrieved${NC}"
        echo ""
        echo "$response" | jq -r '.results'
        return 0
    else
        error=$(echo "$response" | jq -r '.detail // .error')
        echo -e "${RED}✗ Failed to get device info: $error${NC}"
        return 1
    fi
}

# Function to get interface stats
get_interface_stats() {
    local device_id=$1
    local device_name=$2
    
    echo -e "${BLUE}Getting interface statistics for $device_name...${NC}"
    
    response=$(curl -s "$API_URL/device-connection/$device_id/interfaces")
    success=$(echo "$response" | jq -r '.success')
    
    if [ "$success" = "true" ]; then
        echo -e "${GREEN}✓ Interface stats retrieved${NC}"
        echo ""
        echo "$response" | jq
        return 0
    else
        error=$(echo "$response" | jq -r '.detail // .error')
        echo -e "${RED}✗ Failed to get interface stats: $error${NC}"
        return 1
    fi
}

# Function to monitor via SNMP
monitor_snmp() {
    local device_id=$1
    local device_name=$2
    
    echo -e "${BLUE}Monitoring $device_name via SNMP...${NC}"
    
    response=$(curl -s "$API_URL/device-connection/$device_id/snmp")
    success=$(echo "$response" | jq -r '.success')
    
    if [ "$success" = "true" ]; then
        echo -e "${GREEN}✓ SNMP data retrieved${NC}"
        echo ""
        echo "$response" | jq -r '.snmp_data'
        return 0
    else
        error=$(echo "$response" | jq -r '.detail // .error')
        echo -e "${YELLOW}⚠ SNMP monitoring failed: $error${NC}"
        return 1
    fi
}

# Main execution
echo "════════════════════════════════════════════════════════════════════════════════"
echo "📋 STEP 1: Getting list of devices"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

devices=$(curl -s "$API_URL/devices/" | jq -r '.devices')
device_count=$(echo "$devices" | jq -r 'length')

echo "Found $device_count devices"
echo ""

# Get first device for testing
if [ "$device_count" -eq 0 ]; then
    echo -e "${RED}No devices found. Please add devices first.${NC}"
    exit 1
fi

DEVICE_ID=$(echo "$devices" | jq -r '.[0].id')
DEVICE_NAME=$(echo "$devices" | jq -r '.[0].hostname')
DEVICE_IP=$(echo "$devices" | jq -r '.[0].ip_address')

echo "Testing with device:"
echo "  Name: $DEVICE_NAME"
echo "  IP: $DEVICE_IP"
echo "  ID: $DEVICE_ID"
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔍 STEP 2: Testing Connectivity"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

test_connectivity "$DEVICE_ID" "$DEVICE_NAME"
connectivity_result=$?
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔐 STEP 3: Testing SSH Connection"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

if [ $connectivity_result -eq 0 ]; then
    test_ssh "$DEVICE_ID" "$DEVICE_NAME"
    ssh_result=$?
else
    echo -e "${YELLOW}⚠ Skipping SSH test (device not reachable)${NC}"
    ssh_result=1
fi
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "📊 STEP 4: Getting Device Information"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

if [ $ssh_result -eq 0 ]; then
    get_device_info "$DEVICE_ID" "$DEVICE_NAME"
else
    echo -e "${YELLOW}⚠ Skipping (SSH not available)${NC}"
fi
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔌 STEP 5: Getting Interface Statistics"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

if [ $ssh_result -eq 0 ]; then
    get_interface_stats "$DEVICE_ID" "$DEVICE_NAME"
else
    echo -e "${YELLOW}⚠ Skipping (SSH not available)${NC}"
fi
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "📡 STEP 6: SNMP Monitoring"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

monitor_snmp "$DEVICE_ID" "$DEVICE_NAME"
echo ""

echo "════════════════════════════════════════════════════════════════════════════════"
echo "✅ TESTING COMPLETE"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "📝 Summary:"
echo "  • Connectivity Test: $([ $connectivity_result -eq 0 ] && echo -e "${GREEN}PASSED${NC}" || echo -e "${RED}FAILED${NC}")"
echo "  • SSH Connection: $([ $ssh_result -eq 0 ] && echo -e "${GREEN}PASSED${NC}" || echo -e "${RED}FAILED${NC}")"
echo ""
echo "💡 Next Steps:"
echo "  1. Configure credentials: POST /api/v1/credentials/"
echo "  2. Assign credentials to devices: PATCH /api/v1/devices/{id}"
echo "  3. Enable SNMP on devices (community string: public)"
echo "  4. Configure SSH access on devices"
echo ""
echo "📖 For more information, see:"
echo "  • DEVICE_ACCESS_GUIDE.md - Complete connection guide"
echo "  • API documentation: http://localhost:8000/docs"
echo ""
