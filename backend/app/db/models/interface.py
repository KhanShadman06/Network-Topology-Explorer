from sqlalchemy import Column, String, DateTime, ForeignKey, BigInteger, Integer, ARRAY
from sqlalchemy.dialects.postgresql import UUID, INET, MACADDR
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class Interface(Base):
    """Interface model representing network device interfaces"""
    __tablename__ = "interfaces"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False, index=True)
    description = Column(String(500))
    mac_address = Column(MACADDR)
    ip_addresses = Column(ARRAY(INET))
    speed = Column(BigInteger)  # in bps
    mtu = Column(Integer)
    status = Column(String(20), default="unknown")  # up, down, admin-down
    duplex = Column(String(20))  # full, half
    vlan_id = Column(Integer)
    interface_type = Column(String(50))  # ethernet, serial, tunnel, etc.
    last_change = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    device = relationship("Device", back_populates="interfaces")
    source_connections = relationship(
        "Connection",
        foreign_keys="Connection.source_interface_id",
        back_populates="source_interface"
    )
    target_connections = relationship(
        "Connection",
        foreign_keys="Connection.target_interface_id",
        back_populates="target_interface"
    )
    
    def __repr__(self):
        return f"<Interface(name='{self.name}', device_id='{self.device_id}', status='{self.status}')>"
