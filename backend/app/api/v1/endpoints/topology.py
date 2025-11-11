from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.db.session import get_db
from app.services.topology_service import TopologyService

router = APIRouter()


@router.get("/")
async def get_topology(
    include_offline: bool = Query(True),
    db: Session = Depends(get_db)
):
    """
    Get complete network topology
    """
    service = TopologyService(db)
    topology = service.get_topology(include_offline=include_offline)
    return topology


@router.get("/full")
async def get_full_topology(db: Session = Depends(get_db)):
    """
    Get full network graph with all devices and connections
    """
    service = TopologyService(db)
    topology = service.get_full_topology()
    return topology


@router.get("/device/{device_id}")
async def get_device_topology(
    device_id: UUID,
    depth: int = Query(1, ge=1, le=5),
    db: Session = Depends(get_db)
):
    """
    Get topology centered on a specific device
    """
    service = TopologyService(db)
    topology = service.get_device_centric_topology(device_id, depth=depth)
    if not topology:
        raise HTTPException(status_code=404, detail="Device not found")
    return topology


@router.get("/path")
async def get_path_between_devices(
    source_id: UUID = Query(...),
    target_id: UUID = Query(...),
    db: Session = Depends(get_db)
):
    """
    Find shortest path between two devices
    """
    service = TopologyService(db)
    path = service.find_shortest_path(source_id, target_id)
    if not path:
        raise HTTPException(status_code=404, detail="No path found between devices")
    return {"path": path}


@router.post("/refresh")
async def refresh_topology(db: Session = Depends(get_db)):
    """
    Trigger full topology refresh
    """
    service = TopologyService(db)
    job_id = service.trigger_topology_refresh()
    return {"status": "refresh_queued", "job_id": job_id}


@router.get("/layers")
async def get_topology_layers(db: Session = Depends(get_db)):
    """
    Get topology organized by network layers (core, distribution, access)
    """
    service = TopologyService(db)
    layers = service.get_topology_layers()
    return layers


@router.get("/statistics")
async def get_topology_statistics(db: Session = Depends(get_db)):
    """
    Get topology statistics and metrics
    """
    service = TopologyService(db)
    stats = service.get_topology_statistics()
    return stats
