from sqlalchemy import Column, String, DateTime, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class Site(Base):
    """Site/Location model"""
    __tablename__ = "sites"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True, index=True)
    address = Column(String(500))
    latitude = Column(Float)
    longitude = Column(Float)
    parent_site_id = Column(UUID(as_uuid=True), ForeignKey("sites.id", ondelete="SET NULL"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    devices = relationship("Device", back_populates="site")
    parent_site = relationship("Site", remote_side=[id], backref="child_sites")
    
    def __repr__(self):
        return f"<Site(name='{self.name}', address='{self.address}')>"
