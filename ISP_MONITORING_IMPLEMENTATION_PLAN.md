# 🚀 ISP-Grade Traffic Monitoring Implementation Plan

## Overview
Transform the Network Topology Explorer into a full ISP monitoring system with comprehensive traffic visibility, OLT/ONU support, and multi-protocol device monitoring.

---

## 🎯 Implementation Phases

### **Phase 1: Real-Time Metrics Collection** (PRIORITY 1)
**Timeline:** 2-3 days  
**Status:** ⚠️ CRITICAL - Foundation for all monitoring

#### 1.1 Activate Celery Metrics Collection
- [ ] Implement `collect_metrics()` Celery task (currently TODO)
- [ ] Poll devices every 60 seconds (configured in .env)
- [ ] Collect via SNMP (fast) with SSH fallback
- [ ] Store in `device_metrics` table (TimescaleDB)

**Metrics to Collect:**
- CPU utilization (%)
- Memory utilization (%)
- Interface bandwidth (In/Out bps)
- Interface errors/discards
- Temperature (if available)
- Uptime

**Files to Edit:**
- `backend/app/celery/tasks.py` - Implement `collect_metrics()`
- `backend/app/services/device_connection_service.py` - Add bulk metrics collection method

#### 1.2 Create Metrics API Endpoints
- [ ] `/api/v1/devices/{device_id}/metrics/history` - Historical metrics (TimescaleDB queries)
- [ ] `/api/v1/devices/{device_id}/metrics/realtime` - Latest metrics
- [ ] `/api/v1/metrics/aggregate` - Network-wide aggregates

**Files to Create:**
- `backend/app/api/v1/endpoints/metrics.py`

#### 1.3 Update Frontend to Use Real Data
- [ ] Replace `mockInterfaceStats` in `EnhancedDeviceDetail.tsx`
- [ ] Fetch from `/device-connection/{id}/interfaces` API
- [ ] Add auto-refresh every 30 seconds
- [ ] Display historical graphs using Recharts

**Files to Edit:**
- `frontend/src/pages/EnhancedDeviceDetail.tsx`

---

### **Phase 2: NetFlow/sFlow Collector** (PRIORITY 2)
**Timeline:** 3-4 days  
**Status:** ⚠️ CRITICAL - For switch per-device traffic visibility

#### 2.1 NetFlow/sFlow Collector Service
**Why Needed:** Switches don't expose per-device traffic in SNMP - only per-port totals

**Implementation:**
- [ ] Create flow collector service using `pynetflow` or custom UDP listener
- [ ] Parse NetFlow v5/v9/IPFIX and sFlow datagrams
- [ ] Store flow records in PostgreSQL/TimescaleDB
- [ ] Aggregate flows by source/destination IP, MAC, protocol

**Files to Create:**
- `backend/app/services/flow_collector.py`
- `backend/app/db/models/flow_record.py`

**Flow Record Schema:**
```python
class FlowRecord(Base):
    __tablename__ = "flow_records"
    
    id = Column(UUID, primary_key=True)
    timestamp = Column(DateTime, index=True)
    device_id = Column(UUID, ForeignKey("devices.id"))
    src_ip = Column(String(45))  # IPv4/IPv6
    dst_ip = Column(String(45))
    src_port = Column(Integer)
    dst_port = Column(Integer)
    protocol = Column(String(10))  # TCP, UDP, ICMP
    bytes = Column(BigInteger)
    packets = Column(BigInteger)
    interface_in = Column(String(50))
    interface_out = Column(String(50))
```

#### 2.2 Flow Analysis Endpoints
- [ ] `/api/v1/flows/top-talkers` - Top devices by bandwidth
- [ ] `/api/v1/flows/device/{ip}` - Traffic for specific device/customer
- [ ] `/api/v1/flows/interface/{device_id}/{interface}` - Per-port breakdown

#### 2.3 Configure Switches to Export Flows
**Manual Configuration (Document in Guide):**

**Cisco IOS:**
```cisco
ip flow-export version 9
ip flow-export destination <collector-ip> 2055
interface GigabitEthernet0/1
  ip flow ingress
  ip flow egress
```

**Juniper:**
```juniper
set forwarding-options sampling input rate 1
set forwarding-options sampling family inet output flow-server <collector-ip> port 2055
```

---

### **Phase 3: OLT/ONU Support** (PRIORITY 3)
**Timeline:** 4-5 days  
**Status:** ⚠️ CRITICAL - For ISP fiber access networks

#### 3.1 Vendor-Specific SNMP MIBs
- [ ] Add Huawei GPON MIB support (`HUAWEI-GPON-MIB`)
- [ ] Add ZTE EPON MIB support (`ZTE-EPON-MIB`)
- [ ] Add FiberHome/BDCOM/other vendor MIBs
- [ ] Generic GPON OLT discovery fallback

**Files to Create:**
- `backend/app/discovery/gpon_discovery.py`
- `backend/app/services/olt_monitoring_service.py`

#### 3.2 OLT Monitoring Features
**Metrics to Collect:**
- PON interface status (up/down/disabled)
- Number of registered ONUs per PON
- Total bandwidth per PON port
- Optical power levels (Tx/Rx)
- ONU signal quality (BER, FEC errors)
- ONU registration events (online/offline)

**SNMP OIDs (Huawei Example):**
```python
HUAWEI_GPON_OIDS = {
    # PON Interface Table
    'hwGponDeviceOltPortOperStatus': '1.3.6.1.4.1.2011.6.128.1.1.2.43.1.2',
    'hwGponDeviceOltOnuNumber': '1.3.6.1.4.1.2011.6.128.1.1.2.43.1.3',
    
    # ONU Information Table
    'hwGponDeviceOltOnuState': '1.3.6.1.4.1.2011.6.128.1.1.2.46.1.1',
    'hwGponDeviceOltOnuDistance': '1.3.6.1.4.1.2011.6.128.1.1.2.53.1.1',
    'hwGponDeviceOltOnuRxPower': '1.3.6.1.4.1.2011.6.128.1.1.2.51.1.4',
    'hwGponDeviceOltOnuTxPower': '1.3.6.1.4.1.2011.6.128.1.1.2.51.1.5',
    
    # Performance Monitoring
    'hwGponDeviceOltOnuUpTraffic': '1.3.6.1.4.1.2011.6.128.1.1.2.62.1.3',
    'hwGponDeviceOltOnuDownTraffic': '1.3.6.1.4.1.2011.6.128.1.1.2.62.1.4',
}
```

#### 3.3 ONU Device Model Extension
- [ ] Extend `Device` model with ONU-specific fields
- [ ] Create `ONU` relationship to parent OLT
- [ ] Store PON port, slot, position info

**Database Schema Addition:**
```python
class ONUInfo(Base):
    __tablename__ = "onu_info"
    
    id = Column(UUID, primary_key=True)
    device_id = Column(UUID, ForeignKey("devices.id"), unique=True)
    olt_id = Column(UUID, ForeignKey("devices.id"))
    pon_interface = Column(String(50))  # e.g., "GPON 0/1/5"
    onu_id = Column(Integer)
    serial_number = Column(String(50))
    distance_meters = Column(Integer)
    rx_power_dbm = Column(Float)
    tx_power_dbm = Column(Float)
    signal_quality = Column(String(20))  # good/marginal/poor
    last_online = Column(DateTime)
```

#### 3.4 OLT/ONU UI Components
- [ ] OLT device detail page with PON interface list
- [ ] ONU list per PON port (clickable)
- [ ] Optical signal strength graphs
- [ ] ONU registration history
- [ ] Distance vs. signal quality correlation

**Files to Create:**
- `frontend/src/pages/OLTDetail.tsx`
- `frontend/src/components/ONUList.tsx`
- `frontend/src/components/OpticalSignalChart.tsx`

---

### **Phase 4: Multi-Protocol Device Support** (PRIORITY 4)
**Timeline:** 3-4 days

#### 4.1 Device Type Handler System
Create abstraction layer for different device types:

```python
# backend/app/services/device_handlers/
#   - router_handler.py
#   - switch_handler.py  
#   - olt_handler.py
#   - firewall_handler.py
#   - wireless_ap_handler.py

class DeviceHandler(ABC):
    @abstractmethod
    def collect_metrics(self, device: Device) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def get_health_status(self, device: Device) -> HealthStatus:
        pass
    
    @abstractmethod
    def get_traffic_stats(self, device: Device) -> List[InterfaceStats]:
        pass

class RouterHandler(DeviceHandler):
    def collect_metrics(self, device: Device):
        # Router-specific: BGP peers, routing table size, OSPF neighbors
        pass

class OLTHandler(DeviceHandler):
    def collect_metrics(self, device: Device):
        # OLT-specific: PON stats, ONU counts, optical levels
        pass
```

#### 4.2 Vendor Detection & MIB Loading
- [ ] Auto-detect vendor from sysDescr SNMP OID
- [ ] Load vendor-specific MIBs dynamically
- [ ] Fallback to standard MIB-II if vendor unknown

#### 4.3 Custom Metric Types
Extend `DeviceMetric.metric_type` to support:
- Router: `bgp_peers`, `routing_entries`, `ospf_neighbors`
- Switch: `mac_table_size`, `vlan_count`, `stp_root_port`
- OLT: `onu_count`, `pon_bandwidth`, `optical_rx_power`
- Firewall: `active_sessions`, `threats_blocked`, `vpn_tunnels`
- Wireless AP: `client_count`, `channel_utilization`, `signal_strength`

---

### **Phase 5: Health Monitoring & Alerting** (PRIORITY 5)
**Timeline:** 2-3 days

#### 5.1 Health Check System
- [ ] Define health thresholds per device type
- [ ] CPU > 80% = Warning, > 95% = Critical
- [ ] Memory > 85% = Warning, > 95% = Critical
- [ ] Interface errors > 0.1% = Warning, > 1% = Critical
- [ ] ONU Rx power < -27 dBm = Warning, < -30 dBm = Critical

**Files to Create:**
- `backend/app/services/health_monitor.py`
- `backend/app/db/models/alert.py`

#### 5.2 Alert System
- [ ] Store alerts in database
- [ ] Email notifications (SMTP)
- [ ] Webhook notifications (Slack, Discord, Teams)
- [ ] Alert history and acknowledgment

#### 5.3 Health Dashboard
- [ ] Network-wide health overview
- [ ] Active alerts panel
- [ ] Device health trends
- [ ] Predictive alerts (ML-based, future phase)

---

### **Phase 6: Advanced ISP Features** (FUTURE)
**Timeline:** Ongoing

#### 6.1 Customer Traffic Tracking
- [ ] Map customer IDs to IP/MAC addresses
- [ ] Per-customer bandwidth usage reports
- [ ] Quota enforcement integration
- [ ] Billing system integration

#### 6.2 SLA Monitoring
- [ ] Track uptime per device
- [ ] Measure latency/jitter
- [ ] Packet loss percentage
- [ ] SLA compliance reports

#### 6.3 Path Analysis
- [ ] Traceroute visualization
- [ ] Redundant path detection
- [ ] Single point of failure identification
- [ ] Capacity planning

#### 6.4 Configuration Management
- [ ] Automated config backups
- [ ] Config diff/versioning
- [ ] Bulk configuration deployment
- [ ] Compliance checking (RADIUS, ACLs, etc.)

---

## 📦 Additional Dependencies Needed

### Python Packages
```bash
# Add to backend/requirements.txt
pynetflow==0.1.0          # NetFlow/IPFIX parser
nfstream==6.5.3           # Deep packet inspection (alternative)
influxdb-client==1.36.1   # Alternative time-series DB (optional)
scapy==2.5.0              # Already installed (packet analysis)
python-socketio==5.10.0   # WebSocket for real-time updates
aiohttp==3.9.1            # Async HTTP for flow collector
```

### Database Migrations
```bash
# Create new migration for ONU info, flow records
cd backend
alembic revision --autogenerate -m "Add ONU and flow record models"
alembic upgrade head
```

---

## 🔧 Configuration Changes

### .env Updates
```bash
# Flow Collection
NETFLOW_COLLECTOR_PORT=2055
SFLOW_COLLECTOR_PORT=6343
IPFIX_COLLECTOR_PORT=4739

# OLT/ONU Monitoring
GPON_POLL_INTERVAL=300  # 5 minutes
ONU_DISCOVERY_INTERVAL=600  # 10 minutes

# Alerting
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=alerts@yourisp.com
SMTP_PASSWORD=your-password
ALERT_EMAIL_TO=noc@yourisp.com

# Health Thresholds
CPU_WARNING_THRESHOLD=80
CPU_CRITICAL_THRESHOLD=95
MEMORY_WARNING_THRESHOLD=85
MEMORY_CRITICAL_THRESHOLD=95
```

---

## 📊 Expected Outcomes

### After Phase 1 (Metrics Collection)
✅ Real-time CPU, memory, interface stats for all devices  
✅ Historical metrics stored in TimescaleDB  
✅ Traffic graphs showing actual data (no more mocks)  
✅ API endpoints for metrics queries  

### After Phase 2 (NetFlow)
✅ Per-device traffic visibility through switches  
✅ Top talkers identification  
✅ Protocol distribution analysis  
✅ Customer bandwidth usage tracking  

### After Phase 3 (OLT/ONU)
✅ Fiber optic network monitoring  
✅ ONU optical signal levels tracked  
✅ Customer connection quality visibility  
✅ PON port utilization monitoring  

### After Phase 4 (Multi-Protocol)
✅ Support for all ISP device types  
✅ Vendor-specific monitoring  
✅ Unified monitoring interface  
✅ Extensible handler system  

### After Phase 5 (Health & Alerts)
✅ Proactive issue detection  
✅ Automated alerting  
✅ Network health dashboard  
✅ Historical health tracking  

---

## 🚀 Quick Start - Phase 1 Implementation

### Step 1: Implement Metrics Collection Task

Edit `backend/app/celery/tasks.py`:
```python
@celery_app.task(name="app.celery.tasks.collect_metrics")
def collect_metrics():
    """Collect performance metrics from all devices"""
    db = SessionLocal()
    try:
        logger.info("Starting metrics collection")
        
        devices = db.query(Device).filter(Device.status == "online").all()
        from app.db.models.metric import DeviceMetric
        from app.services.device_connection_service import DeviceConnectionService
        
        service = DeviceConnectionService(db)
        
        for device in devices:
            try:
                # Get SNMP metrics (fast)
                snmp_result = service.monitor_snmp(device.id)
                
                if snmp_result.get("success"):
                    snmp_data = snmp_result.get("snmp_data", {})
                    
                    # Store metrics
                    if "sysUpTime" in snmp_data:
                        uptime = DeviceMetric(
                            device_id=device.id,
                            metric_type="uptime",
                            value=float(snmp_data["sysUpTime"]),
                            unit="seconds",
                            time=datetime.utcnow()
                        )
                        db.add(uptime)
                    
                    # Get interface stats
                    iface_result = service.get_interface_stats(device.id)
                    if iface_result.get("success") and "parsed_interfaces" in iface_result:
                        for iface in iface_result["parsed_interfaces"]:
                            # Store bandwidth metrics
                            bw_in = DeviceMetric(
                                device_id=device.id,
                                metric_type=f"bandwidth_in_{iface['name']}",
                                value=iface.get("bytes_in", 0),
                                unit="bps",
                                time=datetime.utcnow()
                            )
                            db.add(bw_in)
                
                db.commit()
                
            except Exception as e:
                logger.error(f"Error collecting metrics for {device.hostname}: {str(e)}")
                db.rollback()
        
        logger.info(f"Metrics collection completed for {len(devices)} devices")
        return {"success": True, "devices_processed": len(devices)}
        
    except Exception as e:
        logger.error(f"Error in metrics collection: {str(e)}")
        return {"success": False, "error": str(e)}
    finally:
        db.close()
```

### Step 2: Schedule Periodic Collection

Add to `backend/app/celery/celery_app.py`:
```python
# Periodic task schedule
celery_app.conf.beat_schedule = {
    'collect-metrics-every-minute': {
        'task': 'app.celery.tasks.collect_metrics',
        'schedule': 60.0,  # Every 60 seconds
    },
    'poll-devices-every-5-minutes': {
        'task': 'app.celery.tasks.poll_devices',
        'schedule': 300.0,
    },
}
```

### Step 3: Update Frontend

Edit `frontend/src/pages/EnhancedDeviceDetail.tsx`:
```typescript
// Replace mockInterfaceStats with API call
const { data: interfaceData } = useQuery({
  queryKey: ['interfaces', id],
  queryFn: () => api.get(`/device-connection/${id}/interfaces`),
  refetchInterval: 30000  // Refresh every 30 seconds
});

const interfaceStats = interfaceData?.parsed_interfaces || [];
```

---

## 📚 Documentation to Create

- [ ] `OLT_ONU_MONITORING_GUIDE.md` - GPON/EPON setup guide
- [ ] `NETFLOW_SETUP_GUIDE.md` - Flow collection configuration
- [ ] `HEALTH_MONITORING_GUIDE.md` - Alerting and thresholds
- [ ] `VENDOR_SPECIFIC_GUIDE.md` - Per-vendor SNMP OIDs

---

## 🎯 Priority Matrix

| Feature | Priority | Difficulty | Impact | Timeline |
|---------|----------|-----------|--------|----------|
| Metrics Collection | 🔥 CRITICAL | Easy | High | 2-3 days |
| NetFlow Collector | 🔥 CRITICAL | Medium | High | 3-4 days |
| OLT/ONU Support | 🔥 CRITICAL | Hard | High | 4-5 days |
| Multi-Protocol | ⚠️ HIGH | Medium | Medium | 3-4 days |
| Health & Alerts | ⚠️ HIGH | Easy | High | 2-3 days |
| Advanced ISP | 📌 MEDIUM | Hard | Medium | Ongoing |

---

## 🤔 Next Steps

### Immediate Actions (This Week):
1. ✅ Review this implementation plan
2. ⏳ Start with Phase 1: Implement `collect_metrics()` task
3. ⏳ Test metrics collection with existing devices
4. ⏳ Update frontend to display real data

### Short Term (Next 2 Weeks):
1. ⏳ Implement NetFlow collector (Phase 2)
2. ⏳ Add OLT/ONU support for primary vendor (Phase 3)
3. ⏳ Create health monitoring system (Phase 5)

### Long Term (Next Month):
1. ⏳ Complete multi-protocol support (Phase 4)
2. ⏳ Add alerting and notifications
3. ⏳ Build advanced ISP features (Phase 6)

---

## 💡 Key Insights

### Why NetFlow is Essential
Standard SNMP on switches only shows **per-port** totals:
- "Port 5: 500 Mbps traffic"

NetFlow shows **per-device** details:
- "Customer 192.168.1.100: 250 Mbps to YouTube"
- "Customer 192.168.1.101: 150 Mbps to Netflix"
- "Customer 192.168.1.102: 100 Mbps peer-to-peer"

### Why OLT/ONU is Different
- **OLT = Central office equipment** (like a DSLAM for fiber)
- **ONU = Customer premises equipment** (like a modem)
- **GPON Protocol** uses different SNMP OIDs than routers/switches
- **Optical Power Levels** are critical for signal quality
- **Vendor-Specific MIBs** required (Huawei, ZTE, FiberHome all different)

### ISP Monitoring Reality
As an ISP, you need to monitor:
1. **Backbone routers** - Standard SNMP ✅ (already works)
2. **Distribution switches** - NetFlow for per-customer visibility ❌ (need to add)
3. **OLT devices** - GPON-specific monitoring ❌ (need to add)
4. **Customer ONUs** - Optical signal quality ❌ (need to add)

---

## 📞 Support & Questions

If you have questions about any phase:
- Provide device make/model for vendor-specific support
- Share sample SNMP walk output for OID identification
- Describe specific use cases for custom features

**Ready to start implementation?** Let me know which phase to begin with!
