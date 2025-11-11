from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID

from app.db.session import get_db
from app.db.models.site import Site
from app.db.models.device import Device

router = APIRouter()


class SiteCreate(BaseModel):
    name: str
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: Optional[str] = None
    parent_site_id: Optional[str] = None


class SiteUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: Optional[str] = None
    parent_site_id: Optional[str] = None


class SiteResponse(BaseModel):
    id: str
    name: str
    address: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    description: Optional[str]
    parent_site_id: Optional[str]
    device_count: int
    created_at: str


@router.get("/", response_model=List[SiteResponse])
async def list_sites(db: Session = Depends(get_db)):
    """List all sites"""
    sites = db.query(Site).all()
    return [
        SiteResponse(
            id=str(site.id),
            name=site.name,
            address=site.address,
            latitude=site.latitude,
            longitude=site.longitude,
            description=site.description,
            parent_site_id=str(site.parent_site_id) if site.parent_site_id else None,
            device_count=len(site.devices) if site.devices else 0,
            created_at=str(site.created_at)
        )
        for site in sites
    ]


@router.post("/", response_model=SiteResponse, status_code=201)
async def create_site(site_data: SiteCreate, db: Session = Depends(get_db)):
    """Create new site"""
    parent_site_uuid = None
    if site_data.parent_site_id:
        try:
            parent_site_uuid = UUID(site_data.parent_site_id)
            # Verify parent site exists
            parent = db.query(Site).filter(Site.id == parent_site_uuid).first()
            if not parent:
                raise HTTPException(status_code=404, detail="Parent site not found")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid parent site ID format")
    
    site = Site(
        name=site_data.name,
        address=site_data.address,
        latitude=site_data.latitude,
        longitude=site_data.longitude,
        description=site_data.description,
        parent_site_id=parent_site_uuid
    )
    
    db.add(site)
    db.commit()
    db.refresh(site)
    
    return SiteResponse(
        id=str(site.id),
        name=site.name,
        address=site.address,
        latitude=site.latitude,
        longitude=site.longitude,
        description=site.description,
        parent_site_id=str(site.parent_site_id) if site.parent_site_id else None,
        device_count=0,
        created_at=str(site.created_at)
    )


@router.get("/{site_id}", response_model=SiteResponse)
async def get_site(site_id: str, db: Session = Depends(get_db)):
    """Get a specific site"""
    try:
        site_uuid = UUID(site_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid site ID format")
    
    site = db.query(Site).filter(Site.id == site_uuid).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    return SiteResponse(
        id=str(site.id),
        name=site.name,
        address=site.address,
        latitude=site.latitude,
        longitude=site.longitude,
        description=site.description,
        parent_site_id=str(site.parent_site_id) if site.parent_site_id else None,
        device_count=len(site.devices) if site.devices else 0,
        created_at=str(site.created_at)
    )


@router.put("/{site_id}", response_model=SiteResponse)
async def update_site(site_id: str, site_data: SiteUpdate, db: Session = Depends(get_db)):
    """Update a site"""
    try:
        site_uuid = UUID(site_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid site ID format")
    
    site = db.query(Site).filter(Site.id == site_uuid).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    # Update fields
    if site_data.name is not None:
        site.name = site_data.name
    if site_data.address is not None:
        site.address = site_data.address
    if site_data.latitude is not None:
        site.latitude = site_data.latitude
    if site_data.longitude is not None:
        site.longitude = site_data.longitude
    if site_data.description is not None:
        site.description = site_data.description
    if site_data.parent_site_id is not None:
        try:
            parent_uuid = UUID(site_data.parent_site_id)
            # Verify parent site exists and prevent circular reference
            if parent_uuid == site_uuid:
                raise HTTPException(status_code=400, detail="Site cannot be its own parent")
            parent = db.query(Site).filter(Site.id == parent_uuid).first()
            if not parent:
                raise HTTPException(status_code=404, detail="Parent site not found")
            site.parent_site_id = parent_uuid
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid parent site ID format")
    
    db.commit()
    db.refresh(site)
    
    return SiteResponse(
        id=str(site.id),
        name=site.name,
        address=site.address,
        latitude=site.latitude,
        longitude=site.longitude,
        description=site.description,
        parent_site_id=str(site.parent_site_id) if site.parent_site_id else None,
        device_count=len(site.devices) if site.devices else 0,
        created_at=str(site.created_at)
    )


@router.delete("/{site_id}", status_code=204)
async def delete_site(site_id: str, db: Session = Depends(get_db)):
    """Delete a site (devices are unassigned, not deleted)"""
    try:
        site_uuid = UUID(site_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid site ID format")
    
    site = db.query(Site).filter(Site.id == site_uuid).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    # Unassign all devices from this site
    db.query(Device).filter(Device.site_id == site_uuid).update({"site_id": None})
    
    # Update child sites to have no parent
    db.query(Site).filter(Site.parent_site_id == site_uuid).update({"parent_site_id": None})
    
    db.delete(site)
    db.commit()
    
    return None


@router.get("/{site_id}/devices")
async def get_site_devices(site_id: str, db: Session = Depends(get_db)):
    """Get devices in a site"""
    try:
        site_uuid = UUID(site_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid site ID format")
    
    site = db.query(Site).filter(Site.id == site_uuid).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    devices = db.query(Device).filter(Device.site_id == site_uuid).all()
    
    return {
        "devices": [
            {
                "id": str(device.id),
                "hostname": device.hostname,
                "ip_address": device.ip_address,
                "device_type": device.device_type,
                "status": device.status,
                "vendor": device.vendor,
                "model": device.model
            }
            for device in devices
        ]
    }
