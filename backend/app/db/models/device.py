from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID, INET
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class Device(Base):
    """Device model representing network devices"""
    __tablename__ = "devices"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hostname = Column(String(255), nullable=False, index=True)
    ip_address = Column(INET, unique=True, nullable=False, index=True)
    management_ip = Column(INET)
    device_type = Column(String(50), index=True)  # router, switch, firewall, etc.
    vendor = Column(String(100))
    model = Column(String(100))
    os_version = Column(String(100))
    serial_number = Column(String(100))
    location = Column(String(255))
    site_id = Column(UUID(as_uuid=True), ForeignKey("sites.id", ondelete="SET NULL"))
    status = Column(String(20), default="unknown", index=True)  # online, offline, unreachable
    last_discovered = Column(DateTime)
    last_seen = Column(DateTime)
    credentials_id = Column(UUID(as_uuid=True), ForeignKey("credentials.id", ondelete="SET NULL"))
    custom_attributes = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    site = relationship("Site", back_populates="devices")
    credentials = relationship("Credential", back_populates="devices")
    interfaces = relationship("Interface", back_populates="device", cascade="all, delete-orphan")
    source_connections = relationship(
        "Connection",
        foreign_keys="Connection.source_device_id",
        back_populates="source_device",
        cascade="all, delete-orphan"
    )
    target_connections = relationship(
        "Connection",
        foreign_keys="Connection.target_device_id",
        back_populates="target_device",
        cascade="all, delete-orphan"
    )
    metrics = relationship("DeviceMetric", back_populates="device", cascade="all, delete-orphan")
    flow_records = relationship("FlowRecord", back_populates="device", cascade="all, delete-orphan")
    olt = relationship("OLT", back_populates="device", uselist=False, cascade="all, delete-orphan")
    alert_rules = relationship("AlertRule", back_populates="device", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="device", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Device(hostname='{self.hostname}', ip='{self.ip_address}', type='{self.device_type}')>"
