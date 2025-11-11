"""
Flow record model for NetFlow/sFlow/IPFIX data
Stores network flow information for traffic analysis and per-device visibility
"""
from sqlalchemy import Column, String, DateTime, Integer, BigInteger, ForeignKey, Index, Float
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class FlowRecord(Base):
    """
    Network flow record model for NetFlow/sFlow/IPFIX data
    
    Stores individual flow records from network devices to enable:
    - Per-device traffic analysis through switches
    - Top talkers identification
    - Protocol distribution analysis
    - Bandwidth usage tracking per IP/MAC
    """
    __tablename__ = "flow_records"
    
    # Primary identification
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    # Source device (switch/router that exported the flow)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Flow metadata
    flow_type = Column(String(20), nullable=False)  # netflow_v5, netflow_v9, ipfix, sflow
    exporter_ip = Column(INET)  # IP of device that sent the flow
    
    # Source information
    src_ip = Column(INET, nullable=False, index=True)  # IPv4 or IPv6
    src_port = Column(Integer)
    src_mac = Column(String(17))  # MAC address (for sFlow)
    src_as = Column(Integer)  # Autonomous System Number
    
    # Destination information
    dst_ip = Column(INET, nullable=False, index=True)
    dst_port = Column(Integer)
    dst_mac = Column(String(17))
    dst_as = Column(Integer)
    
    # Protocol information
    protocol = Column(String(10), index=True)  # TCP, UDP, ICMP, etc.
    protocol_number = Column(Integer)  # IANA protocol number
    
    # Traffic metrics
    bytes = Column(BigInteger, default=0)  # Total bytes transferred
    packets = Column(BigInteger, default=0)  # Total packets transferred
    
    # Flow timing
    flow_start = Column(DateTime)  # When flow started
    flow_end = Column(DateTime)  # When flow ended
    duration_ms = Column(Integer)  # Flow duration in milliseconds
    
    # Interface information
    input_interface = Column(String(50))  # Ingress interface (e.g., "Gi0/1")
    output_interface = Column(String(50))  # Egress interface
    input_snmp_index = Column(Integer)  # SNMP ifIndex for input
    output_snmp_index = Column(Integer)  # SNMP ifIndex for output
    
    # TCP flags (for TCP flows)
    tcp_flags = Column(Integer)  # Cumulative TCP flags
    
    # QoS information
    tos = Column(Integer)  # Type of Service / DSCP
    
    # VLAN information
    vlan_id = Column(Integer)
    
    # Next hop (routing information)
    next_hop_ip = Column(INET)
    
    # Sampling information
    sampling_rate = Column(Integer, default=1)  # Flow sampling rate
    
    # Calculated fields
    bps = Column(Float)  # Bits per second (calculated)
    pps = Column(Float)  # Packets per second (calculated)
    
    # Relationships
    device = relationship("Device", back_populates="flow_records")
    
    # Composite indexes for efficient queries
    __table_args__ = (
        # Time-series queries
        Index('idx_flow_device_time', 'device_id', 'timestamp'),
        
        # Top talkers queries
        Index('idx_flow_src_ip_time', 'src_ip', 'timestamp'),
        Index('idx_flow_dst_ip_time', 'dst_ip', 'timestamp'),
        
        # Protocol analysis
        Index('idx_flow_protocol_time', 'protocol', 'timestamp'),
        
        # Interface analysis
        Index('idx_flow_interface_time', 'device_id', 'input_interface', 'timestamp'),
        
        # Conversation analysis
        Index('idx_flow_conversation', 'src_ip', 'dst_ip', 'protocol', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<FlowRecord({self.src_ip}:{self.src_port} -> {self.dst_ip}:{self.dst_port}, {self.protocol}, {self.bytes} bytes)>"
    
    def to_dict(self):
        """Convert flow record to dictionary for API responses"""
        return {
            "id": str(self.id),
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "device_id": str(self.device_id) if self.device_id else None,
            "flow_type": self.flow_type,
            "src_ip": str(self.src_ip),
            "src_port": self.src_port,
            "dst_ip": str(self.dst_ip),
            "dst_port": self.dst_port,
            "protocol": self.protocol,
            "bytes": self.bytes,
            "packets": self.packets,
            "duration_ms": self.duration_ms,
            "input_interface": self.input_interface,
            "output_interface": self.output_interface,
            "bps": self.bps,
            "pps": self.pps
        }


class FlowSummary(Base):
    """
    Aggregated flow statistics for faster queries
    Pre-aggregated data to avoid scanning millions of flow records
    """
    __tablename__ = "flow_summaries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, nullable=False, index=True)  # Time bucket (e.g., 5-minute intervals)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    
    # Aggregation dimensions
    src_ip = Column(INET, index=True)
    dst_ip = Column(INET, index=True)
    protocol = Column(String(10), index=True)
    input_interface = Column(String(50), index=True)
    
    # Aggregated metrics
    total_bytes = Column(BigInteger, default=0)
    total_packets = Column(BigInteger, default=0)
    flow_count = Column(Integer, default=0)
    avg_bps = Column(Float)
    max_bps = Column(Float)
    
    # Time range covered
    period_start = Column(DateTime)
    period_end = Column(DateTime)
    
    __table_args__ = (
        Index('idx_summary_device_time', 'device_id', 'timestamp'),
        Index('idx_summary_ip_time', 'src_ip', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<FlowSummary({self.src_ip}, {self.total_bytes} bytes, {self.flow_count} flows)>"
