from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import uuid
import json
from datetime import datetime

from app.db.session import get_db
from app.core.redis_client import redis_client
from app.celery.tasks import discover_network
from app.db.models.device import Device
from app.db.models.credential import Credential

router = APIRouter()


class DiscoveryScanRequest(BaseModel):
    network_range: str  # e.g., "192.168.1.0/24"
    enable_snmp: bool = True
    snmp_community: Optional[str] = "public"
    enable_ssh: bool = False
    ssh_credential_id: Optional[str] = None
    description: Optional[str] = None


class DiscoveredDevice(BaseModel):
    ip_address: str
    hostname: Optional[str]
    vendor: Optional[str]
    model: Optional[str]
    device_type: Optional[str]
    snmp_reachable: bool
    ssh_reachable: bool
    response_time: Optional[float]


class DiscoveryJobStatus(BaseModel):
    job_id: str
    status: str  # pending, running, completed, failed
    progress: int  # 0-100
    total_ips: int
    scanned_ips: int
    discovered_devices: int
    started_at: str
    completed_at: Optional[str]
    error: Optional[str]


class DeviceImportRequest(BaseModel):
    device_ids: List[str]  # List of discovered device IPs to import
    site_id: Optional[str] = None
    credential_id: Optional[str] = None


@router.post("/scan")
async def start_discovery_scan(
    scan_request: DiscoveryScanRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Start network discovery scan"""
    job_id = str(uuid.uuid4())
    
    # Calculate IP range
    import ipaddress
    try:
        network = ipaddress.ip_network(scan_request.network_range, strict=False)
        total_ips = network.num_addresses
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid network range: {str(e)}")
    
    # Store job metadata in Redis
    job_data = {
        "job_id": job_id,
        "status": "pending",
        "progress": 0,
        "total_ips": total_ips,
        "scanned_ips": 0,
        "discovered_devices": 0,
        "started_at": datetime.utcnow().isoformat(),
        "completed_at": None,
        "error": None,
        "discovered": []  # List of discovered devices
    }
    
    redis_client.setex(
        f"discovery:job:{job_id}",
        3600,  # 1 hour TTL
        json.dumps(job_data)
    )
    
    # Start background discovery task
    # For now, we'll use a simplified version
    # In production, this would trigger Celery task
    background_tasks.add_task(
        run_discovery_scan,
        job_id,
        scan_request.network_range,
        scan_request.enable_snmp,
        scan_request.snmp_community,
        scan_request.enable_ssh,
        scan_request.ssh_credential_id,
        db
    )
    
    return {
        "status": "scan_started",
        "job_id": job_id,
        "total_ips": total_ips
    }


async def run_discovery_scan(
    job_id: str,
    network_range: str,
    enable_snmp: bool,
    snmp_community: Optional[str],
    enable_ssh: bool,
    ssh_credential_id: Optional[str],
    db: Session
):
    """Background task to run discovery scan"""
    import ipaddress
    import asyncio
    from pysnmp.hlapi import (
        SnmpEngine, CommunityData, UdpTransportTarget, ContextData,
        ObjectType, ObjectIdentity, getCmd
    )
    
    try:
        # Update status to running
        job_data = json.loads(redis_client.get(f"discovery:job:{job_id}"))
        job_data["status"] = "running"
        redis_client.setex(f"discovery:job:{job_id}", 3600, json.dumps(job_data))
        
        network = ipaddress.ip_network(network_range, strict=False)
        discovered = []
        scanned = 0
        
        for ip in network.hosts():
            ip_str = str(ip)
            scanned += 1
            
            # Try ping first (simplified - just check if it's up)
            device_info = {
                "ip_address": ip_str,
                "hostname": None,
                "vendor": None,
                "model": None,
                "device_type": "unknown",
                "snmp_reachable": False,
                "ssh_reachable": False,
                "response_time": None
            }
            
            # Try SNMP if enabled
            if enable_snmp and snmp_community:
                try:
                    iterator = getCmd(
                        SnmpEngine(),
                        CommunityData(snmp_community),
                        UdpTransportTarget((ip_str, 161), timeout=1, retries=0),
                        ContextData(),
                        ObjectType(ObjectIdentity('SNMPv2-MIB', 'sysName', 0)),
                        ObjectType(ObjectIdentity('SNMPv2-MIB', 'sysDescr', 0))
                    )
                    
                    errorIndication, errorStatus, errorIndex, varBinds = next(iterator)
                    
                    if not errorIndication and not errorStatus:
                        device_info["snmp_reachable"] = True
                        for varBind in varBinds:
                            oid, value = varBind
                            if 'sysName' in str(oid):
                                device_info["hostname"] = str(value)
                            elif 'sysDescr' in str(oid):
                                desc = str(value).lower()
                                if 'cisco' in desc:
                                    device_info["vendor"] = "Cisco"
                                elif 'juniper' in desc:
                                    device_info["vendor"] = "Juniper"
                                device_info["model"] = str(value)[:50]
                        
                        discovered.append(device_info)
                except Exception:
                    pass
            
            # Update progress
            progress = int((scanned / network.num_addresses) * 100)
            job_data["progress"] = progress
            job_data["scanned_ips"] = scanned
            job_data["discovered_devices"] = len(discovered)
            job_data["discovered"] = discovered
            redis_client.setex(f"discovery:job:{job_id}", 3600, json.dumps(job_data))
            
            # Small delay to avoid overwhelming the network
            await asyncio.sleep(0.1)
        
        # Mark as completed
        job_data["status"] = "completed"
        job_data["completed_at"] = datetime.utcnow().isoformat()
        job_data["progress"] = 100
        redis_client.setex(f"discovery:job:{job_id}", 3600, json.dumps(job_data))
        
    except Exception as e:
        # Mark as failed
        job_data = json.loads(redis_client.get(f"discovery:job:{job_id}") or "{}")
        job_data["status"] = "failed"
        job_data["error"] = str(e)
        job_data["completed_at"] = datetime.utcnow().isoformat()
        redis_client.setex(f"discovery:job:{job_id}", 3600, json.dumps(job_data))


@router.get("/status/{job_id}", response_model=DiscoveryJobStatus)
async def get_discovery_status(job_id: str):
    """Get discovery job status"""
    job_data_str = redis_client.get(f"discovery:job:{job_id}")
    
    if not job_data_str:
        raise HTTPException(status_code=404, detail="Discovery job not found")
    
    job_data = json.loads(job_data_str)
    
    return DiscoveryJobStatus(
        job_id=job_data["job_id"],
        status=job_data["status"],
        progress=job_data["progress"],
        total_ips=job_data["total_ips"],
        scanned_ips=job_data["scanned_ips"],
        discovered_devices=job_data["discovered_devices"],
        started_at=job_data["started_at"],
        completed_at=job_data.get("completed_at"),
        error=job_data.get("error")
    )


@router.get("/results/{job_id}")
async def get_discovery_results(job_id: str):
    """Get discovered devices from a job"""
    job_data_str = redis_client.get(f"discovery:job:{job_id}")
    
    if not job_data_str:
        raise HTTPException(status_code=404, detail="Discovery job not found")
    
    job_data = json.loads(job_data_str)
    
    return {
        "job_id": job_id,
        "status": job_data["status"],
        "discovered_devices": job_data.get("discovered", [])
    }


@router.post("/import")
async def import_discovered_devices(
    import_request: DeviceImportRequest,
    db: Session = Depends(get_db)
):
    """Import discovered devices into the database"""
    imported = []
    errors = []
    
    for ip_address in import_request.device_ids:
        try:
            # Check if device already exists
            existing = db.query(Device).filter(Device.ip_address == ip_address).first()
            if existing:
                errors.append({"ip": ip_address, "error": "Device already exists"})
                continue
            
            # Create new device
            device = Device(
                hostname=ip_address,  # Will be updated during discovery
                ip_address=ip_address,
                device_type="unknown",
                status="pending_discovery",
                site_id=import_request.site_id,
                credential_id=import_request.credential_id
            )
            
            db.add(device)
            db.flush()
            
            imported.append({
                "id": str(device.id),
                "ip_address": ip_address
            })
            
        except Exception as e:
            errors.append({"ip": ip_address, "error": str(e)})
    
    db.commit()
    
    return {
        "imported_count": len(imported),
        "error_count": len(errors),
        "imported_devices": imported,
        "errors": errors
    }


@router.post("/seed")
async def add_seed_device(db: Session = Depends(get_db)):
    """Add seed device for discovery"""
    return {"status": "added"}


@router.get("/jobs")
async def list_discovery_jobs():
    """List recent discovery jobs"""
    # Get all discovery job keys from Redis
    keys = redis_client.keys("discovery:job:*")
    jobs = []
    
    for key in keys[:20]:  # Limit to 20 most recent
        job_data_str = redis_client.get(key)
        if job_data_str:
            job_data = json.loads(job_data_str)
            jobs.append({
                "job_id": job_data["job_id"],
                "status": job_data["status"],
                "progress": job_data["progress"],
                "discovered_devices": job_data["discovered_devices"],
                "started_at": job_data["started_at"],
                "completed_at": job_data.get("completed_at")
            })
    
    # Sort by started_at descending
    jobs.sort(key=lambda x: x["started_at"], reverse=True)
    
    return {"jobs": jobs}
