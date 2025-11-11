# Quick Start - Device Access & Monitoring

## 🚀 Quick Setup (5 minutes)

### 1. Add Credentials

```bash
# Create SSH credentials
curl -X POST http://localhost:8000/api/v1/credentials/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "default-ssh",
    "username": "admin",
    "password": "your-password",
    "credential_type": "ssh"
  }'

# Get credential ID
CRED_ID=$(curl -s http://localhost:8000/api/v1/credentials/ | jq -r '.credentials[0].id')
echo "Credential ID: $CRED_ID"
```

### 2. Assign to Device

```bash
# Get a device ID
DEVICE_ID=$(curl -s http://localhost:8000/api/v1/devices/ | jq -r '.devices[0].id')

# Assign credentials
curl -X PATCH http://localhost:8000/api/v1/devices/$DEVICE_ID \
  -H "Content-Type: application/json" \
  -d "{\"credentials_id\": \"$CRED_ID\"}"
```

### 3. Test Connection

```bash
# Test connectivity
curl http://localhost:8000/api/v1/device-connection/$DEVICE_ID/connectivity | jq

# Test SSH
curl -X POST http://localhost:8000/api/v1/device-connection/$DEVICE_ID/ssh/connect | jq

# Get device info
curl http://localhost:8000/api/v1/device-connection/$DEVICE_ID/info | jq
```

---

## 📡 Available API Endpoints

### Connectivity Testing
```bash
GET /api/v1/device-connection/{device_id}/connectivity
```
Tests if device is reachable via ping.

### SSH Connection
```bash
POST /api/v1/device-connection/{device_id}/ssh/connect
```
Establishes SSH connection and verifies credentials.

### Execute Commands
```bash
POST /api/v1/device-connection/{device_id}/ssh/execute
Content-Type: application/json

{
  "commands": [
    "show version",
    "show ip interface brief"
  ]
}
```

### Get Device Info
```bash
GET /api/v1/device-connection/{device_id}/info
```
Retrieves comprehensive device information.

### Interface Statistics
```bash
GET /api/v1/device-connection/{device_id}/interfaces
GET /api/v1/device-connection/{device_id}/interfaces?interface=GigabitEthernet0/0
```

### Running Configuration
```bash
GET /api/v1/device-connection/{device_id}/config
```
⚠️ **Warning:** Contains sensitive data

### SNMP Monitoring
```bash
GET /api/v1/device-connection/{device_id}/snmp
```

### Real-time Traffic
```bash
GET /api/v1/device-connection/{device_id}/traffic/realtime
```

### Refresh Device Data
```bash
POST /api/v1/device-connection/{device_id}/refresh
```

---

## 🔧 Device Configuration Examples

### Cisco IOS Router

```cisco
! Enable SSH
configure terminal
hostname router-01
ip domain-name lab.local
crypto key generate rsa modulus 2048
ip ssh version 2

! Create user
username admin privilege 15 secret Admin123!

! Enable on management interface
interface GigabitEthernet0/0
 ip address 192.168.1.1 255.255.255.0
 no shutdown
!

! Enable SNMP
snmp-server community public RO
snmp-server location "Data Center"

! Save
write memory
```

### Juniper JunOS

```junos
set system host-name router-01
set system services ssh
set system services netconf ssh

set system login user admin class super-user
set system login user admin authentication plain-text-password
# Enter: Juniper123!

set snmp community public authorization read-only
set snmp location "Data Center"

commit
```

### MikroTik RouterOS

```mikrotik
/system identity set name=router-01
/ip service enable ssh
/user add name=admin password=Mikro123! group=full
/snmp set enabled=yes community=public location="Office"
```

---

## 🖥️ Web Interface Usage

### From Devices Page:

1. Click on any device
2. View **Device Details** modal
3. Tabs available:
   - **Overview**: Status, IP, model
   - **Interfaces**: Live interface stats
   - **Metrics**: CPU/Memory graphs
   - **Traffic**: Bandwidth charts
   - **Terminal**: SSH console (coming soon)

### From Topology Map:

1. Click node on topology map
2. View connection details
3. Click "View Details" button
4. Access all monitoring features

---

## 🎯 Common Use Cases

### Use Case 1: Check Device Status

```bash
# Quick status check
DEVICE_ID="your-device-id"
curl -s http://localhost:8000/api/v1/device-connection/$DEVICE_ID/connectivity | \
  jq '{reachable, response_time, hostname}'
```

### Use Case 2: View Interface Traffic

```bash
# Get all interfaces
curl -s http://localhost:8000/api/v1/device-connection/$DEVICE_ID/interfaces | \
  jq '.results'

# Specific interface
curl -s "http://localhost:8000/api/v1/device-connection/$DEVICE_ID/interfaces?interface=GigabitEthernet0/0" | \
  jq '.results'
```

### Use Case 3: Execute Custom Commands

```bash
# Run show commands
curl -s -X POST http://localhost:8000/api/v1/device-connection/$DEVICE_ID/ssh/execute \
  -H "Content-Type: application/json" \
  -d '{
    "commands": [
      "show version | include uptime",
      "show ip route | count",
      "show processes cpu sorted | exclude 0.00%"
    ]
  }' | jq '.results'
```

### Use Case 4: Monitor Multiple Devices

```bash
# Get all device IDs
DEVICE_IDS=$(curl -s http://localhost:8000/api/v1/devices/ | jq -r '.devices[].id')

# Test connectivity for all
for id in $DEVICE_IDS; do
  echo "Testing $id..."
  curl -s http://localhost:8000/api/v1/device-connection/$id/connectivity | \
    jq '{hostname, reachable, response_time}'
done
```

### Use Case 5: Backup Configurations

```bash
# Backup all device configs
mkdir -p device-backups

for id in $(curl -s http://localhost:8000/api/v1/devices/ | jq -r '.devices[].id'); do
  hostname=$(curl -s http://localhost:8000/api/v1/devices/$id | jq -r '.hostname')
  echo "Backing up $hostname..."
  
  curl -s http://localhost:8000/api/v1/device-connection/$id/config | \
    jq -r '.results."show running-config"' > "device-backups/${hostname}_$(date +%Y%m%d).txt"
done
```

---

## 🔒 Security Notes

### Credentials Storage

- Passwords are encrypted in database (implementation pending)
- Use environment variables for production
- Never commit credentials to Git
- Implement credential rotation policy

### Access Control

- Add authentication to API endpoints (TODO)
- Implement role-based access
- Log all device access
- Monitor suspicious activity

### Network Security

- Use management VLAN for device access
- Implement ACLs on devices
- Use SSH keys instead of passwords
- Enable SNMPv3 for production

---

## 🐛 Troubleshooting

### Problem: "No credentials configured"

```bash
# Check device has credentials assigned
curl -s http://localhost:8000/api/v1/devices/$DEVICE_ID | jq '.credentials_id'

# If null, assign credentials
curl -X PATCH http://localhost:8000/api/v1/devices/$DEVICE_ID \
  -H "Content-Type: application/json" \
  -d "{\"credentials_id\": \"$CRED_ID\"}"
```

### Problem: "Device is unreachable"

```bash
# Manual ping test
ping -c 3 <device-ip>

# Check backend can reach device
docker exec network-topology-backend ping -c 3 <device-ip>

# Check firewall rules
# Check device management interface is up
```

### Problem: "SSH connection failed"

```bash
# Test SSH manually
ssh admin@<device-ip>

# Check SSH is enabled on device (Cisco)
# show ip ssh

# Check credentials are correct
# Verify SSH version compatibility
```

### Problem: "SNMP not responding"

```bash
# Test SNMP manually
snmpwalk -v2c -c public <device-ip> system

# Check SNMP community string
# Verify SNMP is enabled
# Check ACLs on device
```

---

## 📖 Additional Documentation

- **DEVICE_ACCESS_GUIDE.md** - Complete access guide
- **API Docs** - http://localhost:8000/docs
- **Vendor Guides** - Device-specific configuration

---

## 🧪 Test Script

Run the automated test:

```bash
./test_device_connection.sh
```

This will:
1. List all devices
2. Test connectivity
3. Test SSH connection
4. Retrieve device info
5. Get interface stats
6. Monitor via SNMP

---

## 💡 Tips & Best Practices

1. **Always test connectivity before SSH**
2. **Use batch operations for multiple devices**
3. **Implement caching for frequently accessed data**
4. **Set up periodic polling via Celery**
5. **Monitor API response times**
6. **Log all device access for auditing**
7. **Use read-only credentials when possible**
8. **Implement rate limiting to avoid overwhelming devices**

---

## 🔄 Next Steps

1. ✅ Add credentials for your devices
2. ✅ Test connectivity
3. ✅ Execute sample commands
4. ⏳ Implement web-based SSH terminal
5. ⏳ Add real-time traffic monitoring
6. ⏳ Set up automated discovery
7. ⏳ Configure alerting thresholds

**Ready to start? Run:**
```bash
./test_device_connection.sh
```
