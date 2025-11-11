# 🔐 Device Access & Monitoring Guide

## Overview

This guide explains how to connect to network devices (routers, switches, firewalls) to view traffic, interface statistics, and device details in the Network Topology Explorer.

---

## 🎯 Connection Methods

### 1. **SSH Connection** (Command-Line Access)
Connect to devices to execute commands and retrieve real-time data.

**Supported Vendors:**
- Cisco IOS/IOS-XE/NX-OS
- Juniper JunOS
- Arista EOS
- HPE/Aruba
- MikroTik RouterOS
- Huawei VRP

### 2. **SNMP Monitoring** (Metrics Collection)
Poll devices for interface statistics, CPU/memory usage, and traffic data.

**Supported Versions:**
- SNMPv1 (Basic, insecure)
- SNMPv2c (Community strings)
- SNMPv3 (Secure with authentication)

### 3. **NETCONF/RESTCONF** (API-based)
Modern API-based configuration and monitoring (vendor-specific).

### 4. **Web SSH Terminal** (Browser-based)
Direct SSH terminal access from the web interface.

---

## 📋 Prerequisites

### 1. Device Credentials Setup

Before connecting to devices, you need to store credentials securely:

```bash
# Using the API
curl -X POST http://localhost:8000/api/v1/credentials/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "cisco-default",
    "username": "admin",
    "password": "cisco123",
    "enable_password": "enable123",
    "credential_type": "ssh"
  }'
```

### 2. Assign Credentials to Devices

```bash
# Get credential ID
CRED_ID=$(curl -s http://localhost:8000/api/v1/credentials/ | jq -r '.credentials[0].id')

# Get device ID
DEVICE_ID=$(curl -s http://localhost:8000/api/v1/devices/ | jq -r '.devices[0].id')

# Update device with credentials
curl -X PATCH http://localhost:8000/api/v1/devices/$DEVICE_ID \
  -H "Content-Type: application/json" \
  -d "{\"credentials_id\": \"$CRED_ID\"}"
```

### 3. Network Access Requirements

- **SSH Access**: Port 22 (or custom) must be open
- **SNMP Access**: Port 161 (UDP) for polling
- **Network Connectivity**: Backend must reach device management IPs
- **Firewall Rules**: Allow traffic from your Network Topology Explorer server

---

## 🚀 Usage Examples

### Example 1: View Device Information via SSH

```python
# backend/test_device_connection.py
from app.services.device_connection_service import DeviceConnectionService
from app.db.session import SessionLocal

db = SessionLocal()

# Connect to a device
connection_service = DeviceConnectionService(db)
device_id = "your-device-uuid-here"

# Get device info
result = connection_service.connect_and_execute(
    device_id=device_id,
    commands=["show version", "show ip interface brief"]
)

print(result)
```

### Example 2: Monitor Interface Traffic

```bash
# Get interface statistics
curl -s http://localhost:8000/api/v1/devices/{device_id}/interfaces | jq

# Get real-time metrics
curl -s http://localhost:8000/api/v1/devices/{device_id}/metrics/realtime | jq
```

### Example 3: View Live Traffic on Web UI

1. Navigate to http://localhost:3000/devices
2. Click on any device (e.g., "core-router-01")
3. Go to **"Live Metrics"** tab
4. View:
   - Interface bandwidth usage
   - CPU/Memory utilization
   - Packet statistics
   - Error counters

---

## 🔧 Configuration

### Device-Specific Configuration

#### Cisco IOS/IOS-XE Router

```cisco
! Enable SSH
configure terminal
hostname core-router-01
ip domain-name example.com
crypto key generate rsa modulus 2048
ip ssh version 2

! Create user
username admin privilege 15 secret cisco123

! Enable SNMP
snmp-server community public RO
snmp-server community private RW
snmp-server location "Data Center A"
snmp-server contact "admin@example.com"

! Save configuration
write memory
```

#### Juniper JunOS Router

```junos
# Enable SSH and NETCONF
set system services ssh
set system services netconf ssh

# Create user
set system login user admin class super-user authentication plain-text-password
# Enter password: juniper123

# Enable SNMP
set snmp community public authorization read-only
set snmp location "Data Center A"
set snmp contact "admin@example.com"

# Commit configuration
commit
```

#### Arista EOS Switch

```arista
! Enable SSH
management ssh
  idle-timeout 60
!
username admin privilege 15 secret admin123

! Enable API
management api http-commands
  no shutdown
  protocol https
!

! Enable SNMP
snmp-server community public ro
snmp-server location "Building A"
```

#### MikroTik RouterOS

```mikrotik
# Enable SSH
/ip service enable ssh

# Create user
/user add name=admin password=mikrotik123 group=full

# Enable SNMP
/snmp set enabled=yes contact="admin@example.com" location="Office"
/snmp community add name=public addresses=0.0.0.0/0
```

---

## 📊 Available Commands by Device Type

### Routers

| Command | Cisco IOS | Juniper | Purpose |
|---------|-----------|---------|---------|
| Show interfaces | `show ip interface brief` | `show interfaces terse` | List all interfaces |
| Interface details | `show interface GigabitEthernet0/0` | `show interfaces ge-0/0/0 extensive` | Detailed stats |
| Routing table | `show ip route` | `show route` | View routing table |
| BGP neighbors | `show ip bgp summary` | `show bgp summary` | BGP status |
| OSPF neighbors | `show ip ospf neighbor` | `show ospf neighbor` | OSPF topology |
| CPU/Memory | `show processes cpu` | `show system processes` | Resource usage |
| Version | `show version` | `show version` | System info |
| Uptime | `show version` | `show system uptime` | Device uptime |

### Switches

| Command | Cisco | Arista | Purpose |
|---------|-------|--------|---------|
| MAC table | `show mac address-table` | `show mac address-table` | MAC addresses |
| VLANs | `show vlan brief` | `show vlan` | VLAN configuration |
| Spanning tree | `show spanning-tree` | `show spanning-tree` | STP status |
| Port status | `show interfaces status` | `show interfaces status` | Port states |
| PoE status | `show power inline` | `show power inline` | PoE usage |

### Firewalls

| Command | Palo Alto | Fortinet | Purpose |
|---------|-----------|----------|---------|
| Sessions | `show session all` | `get system session list` | Active sessions |
| Policies | `show running security-policy` | `show firewall policy` | Security rules |
| Threats | `show log threat` | `execute log filter` | Threat logs |
| VPN tunnels | `show vpn tunnel` | `get vpn ipsec tunnel list` | VPN status |

---

## 🖥️ Web Interface Usage

### 1. Device Details Page

**Access:** Click any device from the Devices page or Topology map

**Features:**
- **Overview Tab**: Hostname, IP, status, uptime
- **Interfaces Tab**: All interfaces with real-time statistics
- **Metrics Tab**: CPU, memory, temperature graphs
- **Traffic Tab**: Interface bandwidth charts (last 24h)
- **Logs Tab**: Device logs and events
- **Config Tab**: Running configuration (if available)
- **Terminal Tab**: Web-based SSH terminal

### 2. Live SSH Terminal

**Steps:**
1. Go to device details page
2. Click **"Terminal"** tab
3. Click **"Connect via SSH"** button
4. Terminal opens in browser
5. Execute commands interactively

**Example Commands:**
```bash
# Cisco
show ip interface brief
show running-config
ping 8.8.8.8

# Juniper  
show interfaces terse
show configuration
ping 8.8.8.8 count 5
```

### 3. Interface Traffic Monitoring

**Real-time Dashboard:**
- Navigate to Dashboard → Traffic Overview
- Select time range (1h, 6h, 24h, 7d)
- Filter by device or interface
- View bandwidth utilization graphs
- Monitor packet rate and errors

**Threshold Alerts:**
- Set bandwidth thresholds
- Get notifications when exceeded
- View historical alerts

---

## 🔒 Security Best Practices

### 1. Credential Management

✅ **DO:**
- Store credentials encrypted in database
- Use role-based access control (RBAC)
- Rotate passwords regularly
- Use SSH keys instead of passwords when possible
- Implement credential vaults (HashiCorp Vault)

❌ **DON'T:**
- Store passwords in plain text
- Use default credentials (admin/admin)
- Share credentials across multiple devices
- Commit credentials to Git

### 2. Network Security

✅ **DO:**
- Use management VLANs for device access
- Implement ACLs on device management interfaces
- Enable SSH key authentication
- Use SNMPv3 with encryption
- Log all device access attempts

❌ **DON'T:**
- Expose management interfaces to public internet
- Use SNMPv1 or SNMPv2c in production
- Allow Telnet access
- Disable audit logging

### 3. Access Control

```python
# Example: Implement role-based device access
# backend/app/services/device_access_service.py

def check_device_access(user_id: str, device_id: str, action: str) -> bool:
    """
    Check if user has permission to access device
    
    Actions: read, execute, configure, delete
    """
    user_role = get_user_role(user_id)
    device_criticality = get_device_criticality(device_id)
    
    if action == "configure":
        return user_role in ["admin", "network_engineer"]
    elif action == "execute":
        return user_role in ["admin", "network_engineer", "operator"]
    elif action == "read":
        return True  # All authenticated users
    
    return False
```

---

## 📈 Traffic Analysis Features

### 1. Interface Statistics

**Available Metrics:**
- **Bandwidth**: In/Out bps
- **Packets**: Unicast, Multicast, Broadcast
- **Errors**: CRC, runts, giants
- **Discards**: Input/Output drops
- **Utilization**: Percentage of interface capacity

### 2. Top Talkers

Identify devices/interfaces with highest traffic:
- Top N interfaces by bandwidth
- Top N devices by packet count
- Protocol distribution (TCP, UDP, ICMP)

### 3. Historical Analysis

Query metrics from TimescaleDB:

```sql
-- Get interface bandwidth for last 24 hours
SELECT 
    time_bucket('5 minutes', timestamp) AS time,
    interface_name,
    AVG(bytes_in) / 300 AS avg_bps_in,
    AVG(bytes_out) / 300 AS avg_bps_out
FROM device_metrics
WHERE device_id = 'your-device-uuid'
  AND timestamp > NOW() - INTERVAL '24 hours'
GROUP BY time, interface_name
ORDER BY time DESC;
```

### 4. Traffic Baselines

Establish normal traffic patterns:
- Daily/weekly traffic profiles
- Anomaly detection
- Capacity planning insights

---

## 🛠️ Troubleshooting

### Connection Issues

**Problem:** Cannot connect to device via SSH

**Solutions:**
1. Verify network connectivity:
   ```bash
   ping 10.0.0.1
   telnet 10.0.0.1 22
   ```

2. Check SSH is enabled on device:
   ```cisco
   show ip ssh
   show line vty 0 4
   ```

3. Verify credentials:
   ```bash
   ssh admin@10.0.0.1
   ```

4. Check backend logs:
   ```bash
   docker logs network-topology-backend | grep SSH
   ```

**Problem:** SNMP not responding

**Solutions:**
1. Test SNMP manually:
   ```bash
   snmpwalk -v2c -c public 10.0.0.1 system
   ```

2. Verify SNMP configuration:
   ```cisco
   show snmp community
   show snmp location
   ```

3. Check ACLs:
   ```cisco
   show ip access-lists
   ```

### Performance Issues

**Problem:** Slow data retrieval

**Solutions:**
- Enable connection pooling
- Implement caching (Redis)
- Use batch operations
- Optimize SNMP polling intervals
- Implement rate limiting

---

## 🔄 Automated Discovery

Enable automatic device discovery and monitoring:

```bash
# Trigger discovery for specific device
curl -X POST http://localhost:8000/api/v1/discovery/device/{device_id}

# Trigger network-wide discovery
curl -X POST http://localhost:8000/api/v1/discovery/network \
  -H "Content-Type: application/json" \
  -d '{
    "subnet": "10.0.0.0/24",
    "method": "snmp",
    "community": "public"
  }'

# Schedule periodic discovery
curl -X POST http://localhost:8000/api/v1/discovery/schedule \
  -H "Content-Type: application/json" \
  -d '{
    "interval": 900,
    "enabled": true
  }'
```

---

## 📚 Additional Resources

### Documentation
- [Netmiko Documentation](https://github.com/ktbyers/netmiko)
- [NAPALM Documentation](https://napalm.readthedocs.io/)
- [PySNMP Documentation](https://pysnmp.readthedocs.io/)

### Example Scripts
- Check `/backend/examples/` directory for connection examples
- See `/backend/app/discovery/` for discovery implementations

### Vendor-Specific Guides
- [Cisco IOS SSH Setup](https://www.cisco.com/c/en/us/support/docs/security-vpn/secure-shell-ssh/4145-ssh.html)
- [Juniper NETCONF Guide](https://www.juniper.net/documentation/en_US/junos/topics/concept/netconf-overview.html)
- [Arista API Guide](https://www.arista.com/en/um-eos/eos-command-api-explorer)

---

## 🎓 Next Steps

1. **Add Credentials**: Store device credentials securely
2. **Assign to Devices**: Link credentials to your network devices
3. **Test Connection**: Use API to test SSH/SNMP connectivity
4. **Enable Monitoring**: Start collecting metrics
5. **View Dashboard**: Check real-time traffic and statistics
6. **Set Alerts**: Configure threshold-based notifications

For implementation details, see:
- `IMPLEMENTATION_GUIDE.md` - Backend implementation
- `frontend/README.md` - Frontend components
- `API_REFERENCE.md` - API endpoints
