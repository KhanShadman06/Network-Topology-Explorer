"""
OLT (Optical Line Terminal) and ONU (Optical Network Unit) models

Supports GPON/EPON fiber optic network monitoring for ISP infrastructure.
Tracks:
- OLT devices (PON switches/routers)
- ONUs/ONTs (customer premises equipment)
- PON interfaces and their optical characteristics
- Optical power levels (Rx/Tx)
- Distance measurements
- ONU registration states
"""

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Boolean, Enum as SQLEnum, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.db.session import Base


class PONTechnology(str, enum.Enum):
    """PON Technology Types"""
    GPON = "gpon"       # Gigabit PON (ITU-T G.984)
    EPON = "epon"       # Ethernet PON (IEEE 802.3ah)
    XG_PON = "xg-pon"   # 10G GPON (ITU-T G.987)
    XGS_PON = "xgs-pon" # 10G Symmetric PON (ITU-T G.9807)
    NG_PON2 = "ng-pon2" # Next Generation PON 2 (ITU-T G.989)


class ONUState(str, enum.Enum):
    """ONU Registration States"""
    ONLINE = "online"           # ONU is active and passing traffic
    OFFLINE = "offline"         # ONU is not responding
    LOS = "los"                 # Loss of Signal
    DYING_GASP = "dying_gasp"   # ONU reported power failure
    AUTH_FAILED = "auth_failed" # Authentication failed
    RANGING = "ranging"         # ONU is in ranging state (discovering distance)
    DISCOVERED = "discovered"   # ONU discovered but not yet authorized
    DISABLED = "disabled"       # Administratively disabled


class OLT(Base):
    """
    OLT (Optical Line Terminal) - The fiber distribution switch/router
    
    In GPON/EPON networks, the OLT is the service provider equipment that
    connects to multiple ONUs via fiber optic cables in a point-to-multipoint topology.
    """
    __tablename__ = "olts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False)
    
    # OLT Identification
    vendor = Column(String(100))  # Huawei, ZTE, FiberHome, Nokia, etc.
    model = Column(String(100))
    firmware_version = Column(String(100))
    serial_number = Column(String(100), unique=True)
    
    # PON Technology
    pon_technology = Column(SQLEnum(PONTechnology), default=PONTechnology.GPON)
    max_pon_ports = Column(Integer)  # Total number of PON ports on the OLT
    active_pon_ports = Column(Integer, default=0)
    
    # Capacity
    max_onus_per_port = Column(Integer, default=128)  # Typical GPON split ratio 1:128
    total_onus_supported = Column(Integer)
    current_onu_count = Column(Integer, default=0)
    
    # Vendor-Specific SNMP OIDs (for custom polling)
    vendor_oid_prefix = Column(String(200))  # e.g., "1.3.6.1.4.1.2011" for Huawei
    
    # Management
    management_vlan = Column(Integer)
    nms_ip = Column(String(45))  # Network Management System IP
    
    # Metadata
    location = Column(String(500))
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    device = relationship("Device", back_populates="olt")
    pon_interfaces = relationship("PONInterface", back_populates="olt", cascade="all, delete-orphan")
    onus = relationship("ONU", back_populates="olt", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_olt_device', 'device_id'),
        Index('idx_olt_vendor', 'vendor'),
        Index('idx_olt_serial', 'serial_number'),
    )


class PONInterface(Base):
    """
    PON Interface - A single PON port on an OLT
    
    Each PON port can connect to multiple ONUs in a tree topology.
    Monitors optical characteristics and per-port statistics.
    """
    __tablename__ = "pon_interfaces"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    olt_id = Column(UUID(as_uuid=True), ForeignKey("olts.id", ondelete="CASCADE"), nullable=False)
    
    # Interface Identification
    interface_name = Column(String(100), nullable=False)  # e.g., "GPON 0/1/1", "PON 1/1/1"
    interface_index = Column(Integer)  # SNMP ifIndex
    port_number = Column(Integer)
    slot_number = Column(Integer)
    
    # Administrative State
    admin_status = Column(String(20), default="up")  # up, down, testing
    oper_status = Column(String(20), default="down")  # up, down, dormant
    
    # Optical Characteristics
    tx_power_dbm = Column(Float)  # Transmit power (dBm) - OLT to ONUs
    rx_power_dbm = Column(Float)  # Receive power (dBm) - Average from ONUs
    temperature_celsius = Column(Float)
    voltage_volts = Column(Float)
    bias_current_ma = Column(Float)  # Laser bias current (mA)
    
    # PON Specific
    pon_technology = Column(SQLEnum(PONTechnology))
    wavelength_nm = Column(Integer, default=1490)  # Downstream wavelength (nm), typically 1490nm for GPON
    upstream_wavelength_nm = Column(Integer, default=1310)  # Upstream wavelength (nm), typically 1310nm
    
    # Capacity & Utilization
    max_distance_km = Column(Float, default=20.0)  # Maximum supported distance
    split_ratio = Column(String(20), default="1:64")  # Typical: 1:32, 1:64, 1:128
    max_onus = Column(Integer, default=64)
    active_onus = Column(Integer, default=0)
    
    # Traffic Statistics (aggregate for all ONUs on this PON)
    rx_bytes = Column(Integer, default=0)
    tx_bytes = Column(Integer, default=0)
    rx_packets = Column(Integer, default=0)
    tx_packets = Column(Integer, default=0)
    rx_errors = Column(Integer, default=0)
    tx_errors = Column(Integer, default=0)
    
    # FEC (Forward Error Correction) Statistics
    fec_corrected_bytes = Column(Integer, default=0)
    fec_uncorrectable_blocks = Column(Integer, default=0)
    
    # VLAN Configuration
    pvid = Column(Integer)  # Port VLAN ID
    allowed_vlans = Column(String(500))  # Comma-separated list of allowed VLANs
    
    # Metadata
    description = Column(String(500))
    last_polled = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    olt = relationship("OLT", back_populates="pon_interfaces")
    onus = relationship("ONU", back_populates="pon_interface", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_pon_olt', 'olt_id'),
        Index('idx_pon_name', 'interface_name'),
        Index('idx_pon_status', 'oper_status'),
    )


class ONU(Base):
    """
    ONU (Optical Network Unit) / ONT (Optical Network Terminal)
    
    Customer premises equipment that connects end-user devices to the fiber network.
    Each ONU connects to one PON interface on an OLT.
    """
    __tablename__ = "onus"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    olt_id = Column(UUID(as_uuid=True), ForeignKey("olts.id", ondelete="CASCADE"), nullable=False)
    pon_interface_id = Column(UUID(as_uuid=True), ForeignKey("pon_interfaces.id", ondelete="CASCADE"), nullable=False)
    
    # ONU Identification
    onu_id = Column(Integer, nullable=False)  # ONU ID on the PON (0-127 for GPON 1:128)
    serial_number = Column(String(100), unique=True, nullable=False)  # GPON: Vendor ID + Serial
    mac_address = Column(String(17))  # EPON uses MAC
    vendor_id = Column(String(20))  # e.g., "HWTC" for Huawei
    equipment_id = Column(String(100))  # Model/Equipment identifier
    
    # Customer Information
    customer_name = Column(String(200))
    customer_id = Column(String(100))
    service_profile = Column(String(100))  # Service tier/profile name
    installation_address = Column(String(500))
    
    # Registration & Authentication
    state = Column(SQLEnum(ONUState), default=ONUState.OFFLINE)
    auth_method = Column(String(50))  # password, loid, sn-auth, hybrid
    password = Column(String(200))  # GPON password if used
    loid = Column(String(100))  # Logical ONU ID for authentication
    
    # Optical Characteristics
    rx_power_dbm = Column(Float)  # ONU receive power from OLT (downstream)
    tx_power_dbm = Column(Float)  # ONU transmit power to OLT (upstream)
    distance_meters = Column(Float)  # Physical distance from OLT
    rtt_microseconds = Column(Float)  # Round-trip time
    olt_rx_power_dbm = Column(Float)  # Power received at OLT from this ONU
    
    # Link Quality
    ber = Column(Float)  # Bit Error Rate
    fec_corrected = Column(Integer, default=0)  # FEC corrected errors
    fec_uncorrectable = Column(Integer, default=0)  # FEC uncorrectable errors
    
    # Traffic Statistics
    rx_bytes = Column(Integer, default=0)
    tx_bytes = Column(Integer, default=0)
    rx_packets = Column(Integer, default=0)
    tx_packets = Column(Integer, default=0)
    rx_errors = Column(Integer, default=0)
    tx_errors = Column(Integer, default=0)
    rx_drops = Column(Integer, default=0)
    tx_drops = Column(Integer, default=0)
    
    # Configuration
    bandwidth_profile_upstream = Column(String(100))  # Bandwidth profile name
    bandwidth_profile_downstream = Column(String(100))
    max_bandwidth_upstream_mbps = Column(Integer)
    max_bandwidth_downstream_mbps = Column(Integer)
    cvlan = Column(Integer)  # Customer VLAN
    svlan = Column(Integer)  # Service VLAN
    
    # Device Information
    firmware_version = Column(String(100))
    hardware_version = Column(String(100))
    software_version = Column(String(100))
    
    # Ports (for multi-port ONUs)
    ethernet_ports = Column(Integer, default=1)
    pots_ports = Column(Integer, default=0)  # Plain Old Telephone Service ports
    catv_ports = Column(Integer, default=0)  # Cable TV RF ports
    
    # Alarms & Events
    last_down_cause = Column(String(200))  # Reason for last offline event
    last_dying_gasp = Column(DateTime)  # Last power failure event
    alarm_count_24h = Column(Integer, default=0)
    
    # Timestamps
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime)
    last_online = Column(DateTime)
    last_offline = Column(DateTime)
    uptime_seconds = Column(Integer, default=0)
    
    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    olt = relationship("OLT", back_populates="onus")
    pon_interface = relationship("PONInterface", back_populates="onus")
    
    # Indexes
    __table_args__ = (
        Index('idx_onu_olt', 'olt_id'),
        Index('idx_onu_pon', 'pon_interface_id'),
        Index('idx_onu_serial', 'serial_number'),
        Index('idx_onu_state', 'state'),
        Index('idx_onu_customer', 'customer_id'),
        Index('idx_onu_onu_id', 'onu_id', 'pon_interface_id'),  # Composite index
    )
