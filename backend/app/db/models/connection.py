from sqlalchemy import Column, String, DateTime, ForeignKey, BigInteger, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class Connection(Base):
    """Connection model representing links between devices"""
    __tablename__ = "connections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    source_interface_id = Column(UUID(as_uuid=True), ForeignKey("interfaces.id", ondelete="CASCADE"), nullable=False)
    target_device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    target_interface_id = Column(UUID(as_uuid=True), ForeignKey("interfaces.id", ondelete="CASCADE"), nullable=False)
    link_type = Column(String(50), default="physical")  # physical, logical, vpn
    discovery_protocol = Column(String(20))  # lldp, cdp, snmp
    status = Column(String(20), default="unknown")  # up, down
    bandwidth = Column(BigInteger)  # in bps
    latency = Column(Float)  # in ms
    packet_loss = Column(Float)  # percentage
    discovered_at = Column(DateTime, default=datetime.utcnow)
    verified_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    source_device = relationship("Device", foreign_keys=[source_device_id], back_populates="source_connections")
    target_device = relationship("Device", foreign_keys=[target_device_id], back_populates="target_connections")
    source_interface = relationship("Interface", foreign_keys=[source_interface_id], back_populates="source_connections")
    target_interface = relationship("Interface", foreign_keys=[target_interface_id], back_populates="target_connections")
    
    def __repr__(self):
        return f"<Connection(source='{self.source_device_id}', target='{self.target_device_id}', type='{self.link_type}')>"
