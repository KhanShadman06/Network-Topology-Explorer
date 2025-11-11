#!/usr/bin/env python3
"""
Populate database with mock network devices, connections, and traffic data
for testing and demonstration purposes.
"""
import sys
import random
from datetime import datetime, timedelta
from uuid import uuid4
from sqlalchemy.orm import Session

# Add app to path
sys.path.insert(0, '/app')

from app.db.session import SessionLocal
from app.db.base import Base  # Import to ensure all models are registered
from app.db.models.device import Device
from app.db.models.connection import Connection
from app.db.models.interface import Interface
from app.db.models.metric import DeviceMetric
from app.db.models.flow_record import FlowRecord, FlowSummary
from app.db.models.olt_onu import OLT, PONInterface, ONU

def clear_existing_data(db: Session):
    """Clear existing mock data"""
    print("Clearing existing data...")
    db.query(FlowRecord).delete()
    db.query(FlowSummary).delete()
    db.query(DeviceMetric).delete()
    db.query(ONU).delete()
    db.query(PONInterface).delete()
    db.query(OLT).delete()
    db.query(Interface).delete()
    db.query(Connection).delete()
    db.query(Device).delete()
    db.commit()
    print("✓ Cleared existing data")

def create_mock_devices(db: Session):
    """Create mock network devices"""
    print("\nCreating mock devices...")
    
    devices_data = [
        # Core Routers
        {
            "hostname": "core-router-01",
            "ip_address": "10.0.0.1",
            "device_type": "router",
            "vendor": "Cisco",
            "model": "ASR 9000",
            "os_version": "IOS-XR 7.5.2",
            "status": "active",
            "location": "Data Center A - Rack 1",
        },
        {
            "hostname": "core-router-02",
            "ip_address": "10.0.0.2",
            "device_type": "router",
            "vendor": "Cisco",
            "model": "ASR 9000",
            "os_version": "IOS-XR 7.5.2",
            "status": "active",
            "location": "Data Center A - Rack 2",
        },
        # Distribution Switches
        {
            "hostname": "dist-switch-01",
            "ip_address": "10.0.1.1",
            "device_type": "switch",
            "vendor": "Cisco",
            "model": "Catalyst 9500",
            "os_version": "IOS-XE 17.9.1",
            "status": "active",
            "location": "Data Center A - Rack 3",
        },
        {
            "hostname": "dist-switch-02",
            "ip_address": "10.0.1.2",
            "device_type": "switch",
            "vendor": "Cisco",
            "model": "Catalyst 9500",
            "os_version": "IOS-XE 17.9.1",
            "status": "active",
            "location": "Data Center A - Rack 4",
        },
        {
            "hostname": "dist-switch-03",
            "ip_address": "10.0.1.3",
            "device_type": "switch",
            "vendor": "Arista",
            "model": "7280R3",
            "os_version": "EOS 4.28.3M",
            "status": "active",
            "location": "Data Center B - Rack 1",
        },
        # Access Switches
        {
            "hostname": "access-switch-01",
            "ip_address": "10.0.2.1",
            "device_type": "switch",
            "vendor": "Cisco",
            "model": "Catalyst 9300",
            "os_version": "IOS-XE 17.6.3",
            "status": "active",
            "location": "Building A - Floor 1",
        },
        {
            "hostname": "access-switch-02",
            "ip_address": "10.0.2.2",
            "device_type": "switch",
            "vendor": "Cisco",
            "model": "Catalyst 9300",
            "os_version": "IOS-XE 17.6.3",
            "status": "active",
            "location": "Building A - Floor 2",
        },
        {
            "hostname": "access-switch-03",
            "ip_address": "10.0.2.3",
            "device_type": "switch",
            "vendor": "HP",
            "model": "Aruba 6300M",
            "os_version": "ArubaOS-CX 10.09",
            "status": "active",
            "location": "Building B - Floor 1",
        },
        {
            "hostname": "access-switch-04",
            "ip_address": "10.0.2.4",
            "device_type": "switch",
            "vendor": "Cisco",
            "model": "Catalyst 9300",
            "os_version": "IOS-XE 17.6.3",
            "status": "warning",
            "location": "Building C - Floor 1",
        },
        # Firewall
        {
            "hostname": "firewall-01",
            "ip_address": "10.0.0.254",
            "device_type": "firewall",
            "vendor": "Palo Alto",
            "model": "PA-5220",
            "os_version": "PAN-OS 10.2.3",
            "status": "active",
            "location": "Data Center A - Rack 1",
        },
        # Servers
        {
            "hostname": "server-web-01",
            "ip_address": "10.1.0.10",
            "device_type": "server",
            "vendor": "Dell",
            "model": "PowerEdge R750",
            "os_version": "Ubuntu 22.04",
            "status": "active",
            "location": "Data Center A - Rack 10",
        },
        {
            "hostname": "server-db-01",
            "ip_address": "10.1.0.11",
            "device_type": "server",
            "vendor": "HPE",
            "model": "ProLiant DL380",
            "os_version": "RHEL 8.6",
            "status": "active",
            "location": "Data Center A - Rack 11",
        },
        # Wireless Controller
        {
            "hostname": "wlc-01",
            "ip_address": "10.0.3.1",
            "device_type": "ap",
            "vendor": "Cisco",
            "model": "Catalyst 9800",
            "os_version": "IOS-XE 17.9.1",
            "status": "active",
            "location": "Data Center A - Rack 5",
        }
    ]
    
    devices = []
    for data in devices_data:
        device = Device(
            id=uuid4(),
            hostname=data["hostname"],
            ip_address=data["ip_address"],
            device_type=data["device_type"],
            vendor=data["vendor"],
            model=data["model"],
            os_version=data["os_version"],
            status=data["status"],
            location=data["location"],
            serial_number=data.get("serial_number"),
            last_seen=datetime.utcnow(),
            created_at=datetime.utcnow()
        )
        devices.append(device)
        db.add(device)
    
    db.commit()
    print(f"✓ Created {len(devices)} devices")
    return devices

def create_mock_interfaces(db: Session, devices: list):
    """Create mock interfaces for devices"""
    print("\nCreating mock interfaces...")
    
    interfaces = []
    for device in devices:
        if device.device_type in ['router', 'switch']:
            # Create uplink interfaces
            for i in range(2):
                interface = Interface(
                    id=uuid4(),
                    device_id=device.id,
                    name=f"GigabitEthernet0/{i}",
                    interface_type="ethernet",
                    status="up" if random.random() > 0.1 else "down",
                    mac_address=f"00:1A:2B:3C:4D:{i:02d}",
                    ip_addresses=[f"{str(device.ip_address).rsplit('.', 1)[0]}.{100 + i}"],
                    speed=10000,  # 10 Gbps
                    mtu=9000,
                    description=f"Uplink {i+1}"
                )
                interfaces.append(interface)
                db.add(interface)
            
            # Create access interfaces
            for i in range(24):
                interface = Interface(
                    id=uuid4(),
                    device_id=device.id,
                    name=f"GigabitEthernet1/{i}",
                    interface_type="ethernet",
                    status="up" if random.random() > 0.2 else "down",
                    mac_address=f"00:1A:2B:3C:{i//256:02X}:{i%256:02X}",
                    speed=1000,  # 1 Gbps
                    mtu=1500,
                    description=f"Access Port {i+1}"
                )
                interfaces.append(interface)
                db.add(interface)
        
        elif device.device_type == 'firewall':
            # Outside interface
            interface = Interface(
                id=uuid4(),
                device_id=device.id,
                name="ethernet1/1",
                interface_type="ethernet",
                status="up",
                mac_address="00:1A:2B:FF:FF:01",
                ip_addresses=["203.0.113.1"],
                speed=10000,
                mtu=1500,
                description="Outside Interface"
            )
            interfaces.append(interface)
            db.add(interface)
            
            # Inside interface
            interface = Interface(
                id=uuid4(),
                device_id=device.id,
                name="ethernet1/2",
                interface_type="ethernet",
                status="up",
                mac_address="00:1A:2B:FF:FF:02",
                ip_addresses=[str(device.ip_address)],
                speed=10000,
                mtu=1500,
                description="Inside Interface"
            )
            interfaces.append(interface)
            db.add(interface)
        
        elif device.device_type == 'server':
            interface = Interface(
                id=uuid4(),
                device_id=device.id,
                name="eth0",
                interface_type="ethernet",
                status="up",
                mac_address=f"00:1A:2B:AA:BB:{random.randint(0, 255):02X}",
                ip_addresses=[str(device.ip_address)],
                speed=10000,
                mtu=1500,
                description="Primary NIC"
            )
            interfaces.append(interface)
            db.add(interface)
    
    db.commit()
    print(f"✓ Created {len(interfaces)} interfaces")
    return interfaces

def create_mock_connections(db: Session, devices: list, interfaces: list):
    """Create mock network connections"""
    print("\nCreating mock connections...")
    
    device_map = {d.hostname: d for d in devices}
    interface_map = {}
    for iface in interfaces:
        if iface.device_id not in interface_map:
            interface_map[iface.device_id] = []
        interface_map[iface.device_id].append(iface)
    
    connections_data = [
        # Core to Distribution
        ("core-router-01", "dist-switch-01", "physical", "up", 10000),
        ("core-router-01", "dist-switch-02", "physical", "up", 10000),
        ("core-router-02", "dist-switch-01", "physical", "up", 10000),
        ("core-router-02", "dist-switch-02", "physical", "up", 10000),
        ("core-router-01", "dist-switch-03", "physical", "up", 10000),
        
        # Core to Firewall
        ("core-router-01", "firewall-01", "physical", "up", 10000),
        ("core-router-02", "firewall-01", "physical", "up", 10000),
        
        # Distribution to Access
        ("dist-switch-01", "access-switch-01", "physical", "up", 10000),
        ("dist-switch-01", "access-switch-02", "physical", "up", 10000),
        ("dist-switch-02", "access-switch-03", "physical", "up", 10000),
        ("dist-switch-03", "access-switch-04", "physical", "down", 1000),
        
        # Distribution to Servers
        ("dist-switch-01", "server-web-01", "physical", "up", 10000),
        ("dist-switch-01", "server-db-01", "physical", "up", 10000),
        
        # Distribution to WLC
        ("dist-switch-02", "wlc-01", "physical", "up", 10000),
        
        # Redundant paths
        ("dist-switch-01", "dist-switch-02", "physical", "up", 40000),  # LAG
        ("core-router-01", "core-router-02", "physical", "up", 100000),  # 100G
    ]
    
    connections = []
    used_interfaces = set()
    
    for src_host, dst_host, conn_type, status, bandwidth in connections_data:
        if src_host in device_map and dst_host in device_map:
            src_device = device_map[src_host]
            dst_device = device_map[dst_host]
            
            # Get available interfaces for source and target
            src_ifaces = [iface for iface in interface_map.get(src_device.id, []) if iface.id not in used_interfaces]
            dst_ifaces = [iface for iface in interface_map.get(dst_device.id, []) if iface.id not in used_interfaces]
            
            if src_ifaces and dst_ifaces:
                src_iface = src_ifaces[0]
                dst_iface = dst_ifaces[0]
                
                connection = Connection(
                    id=uuid4(),
                    source_device_id=src_device.id,
                    source_interface_id=src_iface.id,
                    target_device_id=dst_device.id,
                    target_interface_id=dst_iface.id,
                    link_type=conn_type,
                    status=status,
                    bandwidth=bandwidth,
                    discovered_at=datetime.utcnow(),
                    created_at=datetime.utcnow()
                )
                connections.append(connection)
                db.add(connection)
                
                used_interfaces.add(src_iface.id)
                used_interfaces.add(dst_iface.id)
    
    db.commit()
    print(f"✓ Created {len(connections)} connections")
    return connections

def create_mock_metrics(db: Session, devices: list):
    """Create mock device metrics"""
    print("\nCreating mock metrics...")
    
    metrics = []
    metric_types = [
        ('cpu', 'percent'),
        ('memory', 'percent'),
        ('disk', 'percent'),
        ('temperature', 'celsius'),
        ('bandwidth_in', 'bps'),
        ('bandwidth_out', 'bps'),
    ]
    
    for device in devices:
        # Create multiple metric points for time series
        for hours_ago in range(24):
            timestamp = datetime.utcnow() - timedelta(hours=hours_ago)
            
            # CPU Usage
            base_cpu = 30 + (hash(device.hostname) % 20)
            metric = DeviceMetric(
                id=uuid4(),
                device_id=device.id,
                time=timestamp,
                metric_type='cpu',
                value=float(base_cpu + random.randint(-10, 10)),
                unit='percent'
            )
            metrics.append(metric)
            db.add(metric)
            
            # Memory Usage
            base_memory = 40 + (hash(device.hostname) % 30)
            metric = DeviceMetric(
                id=uuid4(),
                device_id=device.id,
                time=timestamp,
                metric_type='memory',
                value=float(base_memory + random.randint(-5, 15)),
                unit='percent'
            )
            metrics.append(metric)
            db.add(metric)
            
            # Bandwidth In
            base_bandwidth = 1_000_000_000 if device.device_type in ['router', 'switch'] else 100_000_000
            metric = DeviceMetric(
                id=uuid4(),
                device_id=device.id,
                time=timestamp,
                metric_type='bandwidth_in',
                value=float(base_bandwidth * random.uniform(0.3, 0.9)),
                unit='bps'
            )
            metrics.append(metric)
            db.add(metric)
            
            # Bandwidth Out
            metric = DeviceMetric(
                id=uuid4(),
                device_id=device.id,
                time=timestamp,
                metric_type='bandwidth_out',
                value=float(base_bandwidth * random.uniform(0.2, 0.7)),
                unit='bps'
            )
            metrics.append(metric)
            db.add(metric)
            
            # Temperature
            metric = DeviceMetric(
                id=uuid4(),
                device_id=device.id,
                time=timestamp,
                metric_type='temperature',
                value=float(45 + random.randint(-5, 15)),
                unit='celsius'
            )
            metrics.append(metric)
            db.add(metric)
    
    db.commit()
    print(f"✓ Created {len(metrics)} metric records")
    return metrics

def create_mock_flow_data(db: Session, devices: list):
    """Create mock NetFlow/sFlow data"""
    print("\nCreating mock flow data...")
    
    protocols = ["TCP", "UDP", "ICMP", "GRE", "ESP"]
    protocol_numbers = {
        "TCP": 6,
        "UDP": 17,
        "ICMP": 1,
        "GRE": 47,
        "ESP": 50
    }
    
    common_ports = [80, 443, 22, 53, 25, 3306, 5432, 6379]
    
    flows = []
    summaries = []
    
    # Generate flow records for the past 24 hours
    for device in devices:
        if device.device_type in ['router', 'switch', 'firewall']:
            # Create flow summaries per hour
            for hours_ago in range(24):
                timestamp = datetime.utcnow() - timedelta(hours=hours_ago)
                period_start = timestamp - timedelta(hours=1)
                
                # Generate traffic based on device type
                if device.device_type == 'router':
                    base_bytes = 10_000_000_000  # 10 GB/hour
                elif device.device_type == 'firewall':
                    base_bytes = 5_000_000_000   # 5 GB/hour
                else:
                    base_bytes = 2_000_000_000   # 2 GB/hour
                
                total_bytes = int(base_bytes * (0.8 + random.random() * 0.4))
                total_packets = int(total_bytes / random.randint(500, 1500))
                flow_count = random.randint(1000, 10000)
                
                summary = FlowSummary(
                    id=uuid4(),
                    device_id=device.id,
                    timestamp=timestamp,
                    src_ip=f"10.{random.randint(1,254)}.0.0",  # Aggregated source network
                    dst_ip=f"172.{random.randint(16,31)}.0.0",  # Aggregated dest network
                    protocol=random.choice(protocols),
                    total_bytes=total_bytes,
                    total_packets=total_packets,
                    flow_count=flow_count,
                    avg_bps=total_bytes * 8 / 3600,  # Bits per second average over the hour
                    max_bps=total_bytes * 8 / 3600 * 1.5,  # Peak is 1.5x average
                    period_start=period_start,
                    period_end=timestamp
                )
                summaries.append(summary)
                db.add(summary)
            
            # Generate individual flow records
            for _ in range(100):
                protocol = random.choice(protocols)
                protocol_num = protocol_numbers.get(protocol, 0)
                src_port = random.choice(common_ports + [random.randint(1024, 65535)])
                dst_port = random.choice(common_ports)
                
                bytes_count = random.randint(1000, 10_000_000)
                packets = random.randint(10, 1000)
                duration_ms = random.randint(100, 60000)
                
                flow_start = datetime.utcnow() - timedelta(minutes=random.randint(0, 1440))
                flow_end = flow_start + timedelta(milliseconds=duration_ms)
                
                flow = FlowRecord(
                    id=uuid4(),
                    timestamp=flow_start,
                    device_id=device.id,
                    flow_type="netflow_v9",
                    exporter_ip=str(device.ip_address),
                    src_ip=f"10.{random.randint(1,254)}.{random.randint(1,254)}.{random.randint(1,254)}",
                    dst_ip=f"172.{random.randint(16,31)}.{random.randint(1,254)}.{random.randint(1,254)}",
                    src_port=src_port,
                    dst_port=dst_port,
                    protocol=protocol,
                    protocol_number=protocol_num,
                    bytes=bytes_count,
                    packets=packets,
                    flow_start=flow_start,
                    flow_end=flow_end,
                    duration_ms=duration_ms,
                    bps=bytes_count * 8 / (duration_ms / 1000) if duration_ms > 0 else 0,
                    pps=packets / (duration_ms / 1000) if duration_ms > 0 else 0,
                    tcp_flags=random.randint(0, 63) if protocol == "TCP" else None
                )
                flows.append(flow)
                db.add(flow)
    
    db.commit()
    print(f"✓ Created {len(flows)} flow records and {len(summaries)} flow summaries")
    return flows, summaries

def create_mock_olts_onus(db: Session, devices: list):
    """Create mock OLT and ONU devices"""
    print("\nCreating mock OLT/ONU data...")
    
    # Find or create OLT devices
    olt_devices_data = [
        {
            "hostname": "olt-01",
            "ip_address": "10.0.10.1",
            "device_type": "olt",
            "vendor": "Huawei",
            "model": "MA5800-X17",
            "os_version": "V800R021C00",
            "status": "online",
            "location": "Central Office - Floor 2"
        },
        {
            "hostname": "olt-02",
            "ip_address": "10.0.10.2",
            "device_type": "olt",
            "vendor": "Nokia",
            "model": "7360 ISAM FX-16",
            "os_version": "R18.8",
            "status": "online",
            "location": "Central Office - Floor 2"
        },
        {
            "hostname": "olt-03",
            "ip_address": "10.0.10.3",
            "device_type": "olt",
            "vendor": "ZTE",
            "model": "C320",
            "os_version": "V2.1.8",
            "status": "online",
            "location": "Remote Site A"
        }
    ]
    
    olt_devices = []
    for data in olt_devices_data:
        device = Device(
            id=uuid4(),
            hostname=data["hostname"],
            ip_address=data["ip_address"],
            device_type=data["device_type"],
            vendor=data["vendor"],
            model=data["model"],
            os_version=data["os_version"],
            status=data["status"],
            location=data["location"],
            last_seen=datetime.utcnow(),
            created_at=datetime.utcnow()
        )
        olt_devices.append(device)
        db.add(device)
    
    db.commit()
    
    # Create OLT records
    olts = []
    pon_interfaces = []
    onus = []
    
    for olt_device in olt_devices:
        # Determine specs based on vendor
        if olt_device.vendor == "Huawei":
            max_pon_ports = 16
            max_onus_per_port = 128
            pon_tech = "gpon"
        elif olt_device.vendor == "Nokia":
            max_pon_ports = 16
            max_onus_per_port = 64
            pon_tech = "xgs-pon"
        else:  # ZTE
            max_pon_ports = 16
            max_onus_per_port = 128
            pon_tech = "gpon"
        
        olt = OLT(
            id=uuid4(),
            device_id=olt_device.id,
            vendor=olt_device.vendor,
            model=olt_device.model,
            firmware_version=olt_device.os_version,
            serial_number=f"SN{random.randint(100000, 999999)}",
            pon_technology=pon_tech,
            max_pon_ports=max_pon_ports,
            active_pon_ports=random.randint(8, max_pon_ports),
            max_onus_per_port=max_onus_per_port,
            total_onus_supported=max_pon_ports * max_onus_per_port,
            current_onu_count=0,  # Will update after creating ONUs
            management_vlan=100,
            location=olt_device.location,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        olts.append(olt)
        db.add(olt)
        
        # Create PON interfaces
        for port_num in range(1, 9):  # Create 8 PON ports
            pon_interface = PONInterface(
                id=uuid4(),
                olt_id=olt.id,
                interface_name=f"GPON 0/{port_num}" if pon_tech == "gpon" else f"XGS-PON 0/{port_num}",
                interface_index=port_num,
                port_number=port_num,
                slot_number=0,
                admin_status="up",
                oper_status="up" if random.random() > 0.1 else "down",
                pon_technology=pon_tech,
                tx_power_dbm=2.5 + random.uniform(-0.5, 0.5),
                rx_power_dbm=-20.5 + random.uniform(-3, 3),
                temperature_celsius=45.0 + random.uniform(-5, 10),
                voltage_volts=3.3 + random.uniform(-0.1, 0.1),
                bias_current_ma=random.uniform(20, 40),
                wavelength_nm=1490,
                upstream_wavelength_nm=1310,
                max_distance_km=20.0,
                split_ratio="1:64" if pon_tech == "gpon" else "1:32",
                max_onus=max_onus_per_port,
                active_onus=0,  # Will update after creating ONUs
                rx_bytes=random.randint(100000000, 1000000000),
                tx_bytes=random.randint(100000000, 1000000000),
                rx_packets=random.randint(100000, 1000000),
                tx_packets=random.randint(100000, 1000000),
                rx_errors=random.randint(0, 100),
                tx_errors=random.randint(0, 100),
                fec_corrected_bytes=random.randint(0, 10000),
                fec_uncorrectable_blocks=random.randint(0, 10),
                pvid=100,
                allowed_vlans="100,200,300",
                description=f"PON Port {port_num}",
                last_polled=datetime.utcnow(),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            pon_interfaces.append(pon_interface)
            db.add(pon_interface)
            
            # Create ONUs on this PON interface
            onus_per_port = random.randint(8, 32)
            for onu_num in range(1, onus_per_port + 1):
                onu_state = random.choice(["online", "online", "online", "offline", "los"])
                
                onu = ONU(
                    id=uuid4(),
                    olt_id=olt.id,
                    pon_interface_id=pon_interface.id,
                    onu_id=onu_num,
                    serial_number=f"{olt_device.vendor[:4].upper()}{random.randint(10000000, 99999999):08d}",
                    mac_address=f"{random.randint(0, 255):02X}:{random.randint(0, 255):02X}:{random.randint(0, 255):02X}:{random.randint(0, 255):02X}:{random.randint(0, 255):02X}:{random.randint(0, 255):02X}",
                    vendor_id=olt_device.vendor[:4].upper(),
                    equipment_id=f"HG8xxx" if olt_device.vendor == "Huawei" else "ONT-MODEL",
                    customer_name=f"Customer-{port_num:02d}-{onu_num:03d}",
                    customer_id=f"CUST{port_num:02d}{onu_num:03d}",
                    service_profile="default-profile",
                    installation_address=f"Street {port_num}, House {onu_num}",
                    state=onu_state,
                    auth_method="sn-auth",
                    firmware_version=f"V{random.randint(1, 5)}.{random.randint(0, 9)}.{random.randint(0, 99)}",
                    hardware_version=f"HW_v{random.randint(1, 3)}",
                    software_version=f"SW_v{random.randint(1, 5)}.{random.randint(0, 9)}",
                    bandwidth_profile_upstream="UP-10M",
                    bandwidth_profile_downstream="DOWN-100M",
                    max_bandwidth_upstream_mbps=10,
                    max_bandwidth_downstream_mbps=100,
                    cvlan=random.randint(100, 200),
                    svlan=random.randint(1000, 2000),
                    rx_power_dbm=-25.5 + random.uniform(-5, 5) if onu_state == "online" else None,
                    tx_power_dbm=2.5 + random.uniform(-1, 1) if onu_state == "online" else None,
                    distance_meters=float(random.randint(100, 15000)) if onu_state == "online" else None,
                    rtt_microseconds=float(random.randint(10, 100)) if onu_state == "online" else None,
                    olt_rx_power_dbm=-25.0 + random.uniform(-3, 3) if onu_state == "online" else None,
                    ber=random.uniform(1e-12, 1e-9) if onu_state == "online" else None,
                    fec_corrected=random.randint(0, 100) if onu_state == "online" else 0,
                    fec_uncorrectable=random.randint(0, 5) if onu_state == "online" else 0,
                    rx_bytes=random.randint(100000, 1000000) if onu_state == "online" else 0,
                    tx_bytes=random.randint(100000, 1000000) if onu_state == "online" else 0,
                    rx_packets=random.randint(1000, 10000) if onu_state == "online" else 0,
                    tx_packets=random.randint(1000, 10000) if onu_state == "online" else 0,
                    rx_errors=random.randint(0, 10),
                    tx_errors=random.randint(0, 10),
                    rx_drops=random.randint(0, 5),
                    tx_drops=random.randint(0, 5),
                    ethernet_ports=random.choice([1, 2, 4]),
                    pots_ports=random.choice([0, 1, 2]),
                    catv_ports=random.choice([0, 1]),
                    alarm_count_24h=random.randint(0, 5) if onu_state != "online" else 0,
                    uptime_seconds=random.randint(0, 2592000) if onu_state == "online" else 0,
                    first_seen=datetime.utcnow() - timedelta(days=random.randint(1, 365)),
                    last_seen=datetime.utcnow() if onu_state == "online" else datetime.utcnow() - timedelta(hours=random.randint(1, 72)),
                    last_online=datetime.utcnow() - timedelta(hours=random.randint(1, 720)) if onu_state == "online" else None,
                    last_offline=datetime.utcnow() - timedelta(hours=random.randint(1, 24)) if onu_state != "online" else None,
                    last_down_cause="LOS" if onu_state == "los" else "Power failure" if onu_state == "offline" else None,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                onus.append(onu)
                db.add(onu)
            
            # Update PON interface active ONUs count
            pon_interface.active_onus = onus_per_port
        
        # Update OLT current ONU count
        olt.current_onu_count = sum(pi.active_onus for pi in pon_interfaces if pi.olt_id == olt.id)
    
    db.commit()
    print(f"✓ Created {len(olts)} OLTs, {len(pon_interfaces)} PON interfaces, and {len(onus)} ONUs")
    return olts, pon_interfaces, onus

def main():
    """Main function to populate all mock data"""
    print("=" * 60)
    print("Populating Network Topology Explorer with Mock Data")
    print("=" * 60)
    
    db = SessionLocal()
    
    try:
        # Clear existing data
        clear_existing_data(db)
        
        # Create mock data
        devices = create_mock_devices(db)
        interfaces = create_mock_interfaces(db, devices)
        connections = create_mock_connections(db, devices, interfaces)
        olts, pon_interfaces, onus = create_mock_olts_onus(db, devices)
        metrics = create_mock_metrics(db, devices)
        flows, summaries = create_mock_flow_data(db, devices)
        
        print("\n" + "=" * 60)
        print("✓ Mock Data Population Complete!")
        print("=" * 60)
        print(f"\nSummary:")
        print(f"  • {len(devices)} devices")
        print(f"  • {len(interfaces)} interfaces")
        print(f"  • {len(connections)} connections")
        print(f"  • {len(olts)} OLTs with {len(pon_interfaces)} PON ports and {len(onus)} ONUs")
        print(f"  • {len(metrics)} metric records")
        print(f"  • {len(flows)} flow records")
        print(f"  • {len(summaries)} flow summaries")
        print("\nYou can now view this data in the UI:")
        print("  • Dashboard: http://localhost:3000")
        print("  • Topology: http://localhost:3000/topology")
        print("  • Devices: http://localhost:3000/devices")
        print("  • Flow Analysis: http://localhost:3000/flows")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
