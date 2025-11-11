from sqlalchemy import Column, String, DateTime, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class Credential(Base):
    """Credential model for storing encrypted device credentials"""
    __tablename__ = "credentials"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True, index=True)
    username = Column(String(255))
    password_encrypted = Column(LargeBinary)
    ssh_key_encrypted = Column(LargeBinary)
    snmp_community_encrypted = Column(LargeBinary)
    enable_password_encrypted = Column(LargeBinary)
    credential_type = Column(String(50))  # ssh, snmp, api, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    devices = relationship("Device", back_populates="credentials")
    
    def __repr__(self):
        return f"<Credential(name='{self.name}', type='{self.credential_type}')>"
