from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

from app.db.session import Base


class TopologySnapshot(Base):
    """Topology snapshot model for historical comparison"""
    __tablename__ = "topology_snapshots"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    snapshot_date = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    topology_data = Column(JSON, nullable=False)  # Full topology graph
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<TopologySnapshot(date='{self.snapshot_date}')>"
