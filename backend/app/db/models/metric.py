from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.session import Base


class DeviceMetric(Base):
    """Device metrics model for time-series data"""
    __tablename__ = "device_metrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    time = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    metric_type = Column(String(50), nullable=False, index=True)  # cpu, memory, bandwidth_in, bandwidth_out, etc.
    value = Column(Float, nullable=False)
    unit = Column(String(20))  # percent, bytes, bps, etc.
    
    # Relationships
    device = relationship("Device", back_populates="metrics")
    
    # Composite index for efficient time-series queries
    __table_args__ = (
        Index('idx_device_metric_time', 'device_id', 'metric_type', 'time'),
    )
    
    def __repr__(self):
        return f"<DeviceMetric(device_id='{self.device_id}', type='{self.metric_type}', value={self.value})>"
