from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.db.session import get_db
from app.db.models.device import Device
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceResponse, DeviceListResponse
from app.services.device_service import DeviceService

router = APIRouter()


@router.get("/", response_model=DeviceListResponse)
async def list_devices(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    site: Optional[str] = None,
    status: Optional[str] = None,
    device_type: Optional[str] = None,
    vendor: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get list of devices with optional filtering
    """
    service = DeviceService(db)
    devices, total = service.get_devices(
        skip=skip,
        limit=limit,
        site=site,
        status=status,
        device_type=device_type,
        vendor=vendor
    )
    
    return {
        "devices": devices,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(device_id: UUID, db: Session = Depends(get_db)):
    """
    Get device by ID
    """
    service = DeviceService(db)
    device = service.get_device(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.post("/", response_model=DeviceResponse, status_code=201)
async def create_device(device: DeviceCreate, db: Session = Depends(get_db)):
    """
    Create new device
    """
    service = DeviceService(db)
    return service.create_device(device)


@router.put("/{device_id}", response_model=DeviceResponse)
async def update_device(
    device_id: UUID,
    device: DeviceUpdate,
    db: Session = Depends(get_db)
):
    """
    Update device
    """
    service = DeviceService(db)
    updated_device = service.update_device(device_id, device)
    if not updated_device:
        raise HTTPException(status_code=404, detail="Device not found")
    return updated_device


@router.delete("/{device_id}", status_code=204)
async def delete_device(device_id: UUID, db: Session = Depends(get_db)):
    """
    Delete device
    """
    service = DeviceService(db)
    if not service.delete_device(device_id):
        raise HTTPException(status_code=404, detail="Device not found")


@router.get("/{device_id}/interfaces")
async def get_device_interfaces(device_id: UUID, db: Session = Depends(get_db)):
    """
    Get all interfaces for a device
    """
    service = DeviceService(db)
    interfaces = service.get_device_interfaces(device_id)
    return {"interfaces": interfaces}


@router.get("/{device_id}/neighbors")
async def get_device_neighbors(device_id: UUID, db: Session = Depends(get_db)):
    """
    Get neighbor devices
    """
    service = DeviceService(db)
    neighbors = service.get_device_neighbors(device_id)
    return {"neighbors": neighbors}


@router.get("/{device_id}/metrics")
async def get_device_metrics(
    device_id: UUID,
    metric_type: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get device metrics
    """
    service = DeviceService(db)
    metrics = service.get_device_metrics(
        device_id,
        metric_type=metric_type,
        start_time=start_time,
        end_time=end_time
    )
    return {"metrics": metrics}


@router.post("/{device_id}/discover")
async def discover_device(device_id: UUID, db: Session = Depends(get_db)):
    """
    Trigger manual device discovery
    """
    service = DeviceService(db)
    result = service.trigger_discovery(device_id)
    return {"status": "discovery_queued", "job_id": result}
