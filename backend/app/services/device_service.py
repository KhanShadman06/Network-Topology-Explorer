from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from typing import List, Tuple, Optional
from uuid import UUID
from datetime import datetime

from app.db.models.device import Device
from app.db.models.interface import Interface
from app.db.models.connection import Connection
from app.schemas.device import DeviceCreate, DeviceUpdate


class DeviceService:
    """Service for device management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_devices(
        self,
        skip: int = 0,
        limit: int = 100,
        site: Optional[str] = None,
        status: Optional[str] = None,
        device_type: Optional[str] = None,
        vendor: Optional[str] = None
    ) -> Tuple[List[Device], int]:
        """Get devices with filtering and pagination"""
        query = self.db.query(Device)
        
        # Apply filters
        if site:
            query = query.filter(Device.location.ilike(f"%{site}%"))
        if status:
            query = query.filter(Device.status == status)
        if device_type:
            query = query.filter(Device.device_type == device_type)
        if vendor:
            query = query.filter(Device.vendor.ilike(f"%{vendor}%"))
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        devices = query.offset(skip).limit(limit).all()
        
        return devices, total
    
    def get_device(self, device_id: UUID) -> Optional[Device]:
        """Get device by ID"""
        return self.db.query(Device).filter(Device.id == device_id).first()
    
    def create_device(self, device: DeviceCreate) -> Device:
        """Create new device"""
        db_device = Device(**device.dict())
        self.db.add(db_device)
        self.db.commit()
        self.db.refresh(db_device)
        return db_device
    
    def update_device(self, device_id: UUID, device: DeviceUpdate) -> Optional[Device]:
        """Update device"""
        db_device = self.get_device(device_id)
        if not db_device:
            return None
        
        # Update fields
        update_data = device.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_device, field, value)
        
        db_device.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(db_device)
        return db_device
    
    def delete_device(self, device_id: UUID) -> bool:
        """Delete device"""
        db_device = self.get_device(device_id)
        if not db_device:
            return False
        
        self.db.delete(db_device)
        self.db.commit()
        return True
    
    def get_device_interfaces(self, device_id: UUID) -> List[Interface]:
        """Get all interfaces for a device"""
        return self.db.query(Interface).filter(Interface.device_id == device_id).all()
    
    def get_device_neighbors(self, device_id: UUID) -> List[Device]:
        """Get neighbor devices"""
        # Get connections where this device is source or target
        connections = self.db.query(Connection).filter(
            or_(
                Connection.source_device_id == device_id,
                Connection.target_device_id == device_id
            )
        ).all()
        
        # Extract neighbor device IDs
        neighbor_ids = set()
        for conn in connections:
            if conn.source_device_id == device_id:
                neighbor_ids.add(conn.target_device_id)
            else:
                neighbor_ids.add(conn.source_device_id)
        
        # Get neighbor devices
        neighbors = self.db.query(Device).filter(Device.id.in_(neighbor_ids)).all()
        return neighbors
    
    def get_device_metrics(
        self,
        device_id: UUID,
        metric_type: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None
    ) -> List:
        """Get device metrics"""
        from app.db.models.metric import DeviceMetric
        
        query = self.db.query(DeviceMetric).filter(DeviceMetric.device_id == device_id)
        
        if metric_type:
            query = query.filter(DeviceMetric.metric_type == metric_type)
        if start_time:
            query = query.filter(DeviceMetric.time >= start_time)
        if end_time:
            query = query.filter(DeviceMetric.time <= end_time)
        
        return query.order_by(DeviceMetric.time.desc()).limit(1000).all()
    
    def trigger_discovery(self, device_id: UUID) -> str:
        """Trigger manual device discovery"""
        # This would queue a Celery task
        from app.celery.tasks import discover_device
        
        result = discover_device.delay(str(device_id))
        return result.id
