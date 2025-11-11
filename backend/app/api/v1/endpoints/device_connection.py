"""
Device Connection API Endpoints
Provides REST APIs for connecting to and monitoring network devices
"""
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

from app.db.session import get_db
from app.services.device_connection_service import DeviceConnectionService

router = APIRouter()


class CommandRequest(BaseModel):
    commands: List[str]


class SNMPRequest(BaseModel):
    community: Optional[str] = "public"
    version: Optional[str] = "2c"


class ConnectivityTest(BaseModel):
    timeout: Optional[int] = 5


@router.get("/{device_id}/connectivity")
async def test_device_connectivity(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Test if device is reachable via ping
    
    **Returns:**
    - reachable: Boolean indicating connectivity
    - response_time: Average ping time in ms
    - ip_address: Device IP
    """
    service = DeviceConnectionService(db)
    result = service.test_connectivity(device_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@router.post("/{device_id}/ssh/connect")
async def connect_ssh(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Test SSH connectivity to device
    
    **Requires:**
    - Device must have credentials configured
    - SSH must be enabled on device
    - Network connectivity to device
    
    **Returns:**
    - success: Boolean
    - device_type: Netmiko device type
    - hostname: Device hostname
    """
    service = DeviceConnectionService(db)
    result = service.connect_ssh(device_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    # Don't return the connection object
    return {
        "success": result["success"],
        "device_type": result.get("device_type"),
        "hostname": result.get("hostname"),
        "message": "SSH connection successful"
    }


@router.post("/{device_id}/ssh/execute")
async def execute_commands(
    device_id: UUID,
    request: CommandRequest,
    db: Session = Depends(get_db)
):
    """
    Execute commands on device via SSH
    
    **Request Body:**
    ```json
    {
        "commands": [
            "show version",
            "show ip interface brief"
        ]
    }
    ```
    
    **Returns:**
    - results: Dictionary with command outputs
    - timestamp: Execution timestamp
    
    **Example:**
    ```bash
    curl -X POST http://localhost:8000/api/v1/device-connection/{device_id}/ssh/execute \\
      -H "Content-Type: application/json" \\
      -d '{"commands": ["show version"]}'
    ```
    """
    service = DeviceConnectionService(db)
    result = service.execute_commands(device_id, request.commands)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@router.get("/{device_id}/info")
async def get_device_info(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get comprehensive device information
    
    Executes vendor-specific commands to retrieve:
    - System version and model
    - Interface list and status
    - Hardware inventory
    - CPU and memory usage
    
    **Returns:**
    - Device information from multiple show commands
    """
    service = DeviceConnectionService(db)
    result = service.get_device_info(device_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@router.get("/{device_id}/interfaces")
async def get_interface_stats(
    device_id: UUID,
    interface: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get interface statistics
    
    **Query Parameters:**
    - interface (optional): Specific interface name (e.g., "GigabitEthernet0/0")
    
    **Returns:**
    - Interface statistics including bandwidth, packets, errors
    - If interface specified, returns detailed stats for that interface
    - If not specified, returns stats for all interfaces
    """
    service = DeviceConnectionService(db)
    result = service.get_interface_stats(device_id, interface)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@router.get("/{device_id}/config")
async def get_running_config(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Retrieve device running configuration
    
    **Warning:** This may contain sensitive information
    
    **Returns:**
    - Running configuration text
    
    **Access Control:** Requires admin privileges (TODO: implement)
    """
    service = DeviceConnectionService(db)
    result = service.get_running_config(device_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@router.get("/{device_id}/snmp")
async def monitor_snmp(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Monitor device via SNMP
    
    Queries basic SNMP OIDs:
    - sysDescr: System description
    - sysUpTime: System uptime
    - sysName: System name
    - ifNumber: Number of interfaces
    
    **Requires:**
    - SNMP credentials configured for device
    - SNMP enabled on device
    
    **Returns:**
    - SNMP data from device
    """
    service = DeviceConnectionService(db)
    result = service.monitor_snmp(device_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return result


@router.get("/{device_id}/traffic/realtime")
async def get_realtime_traffic(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get real-time traffic statistics for all interfaces
    
    **Returns:**
    - Per-interface bandwidth (in/out)
    - Packet rates
    - Error counts
    - Utilization percentage
    
    **Note:** This requires SNMP or periodic polling to be configured
    """
    service = DeviceConnectionService(db)
    
    # Get interface stats via SNMP (faster than SSH)
    snmp_result = service.monitor_snmp(device_id)
    
    if not snmp_result.get("success"):
        # Fallback to SSH if SNMP fails
        ssh_result = service.get_interface_stats(device_id)
        return ssh_result
    
    return snmp_result


@router.post("/{device_id}/refresh")
async def refresh_device_data(
    device_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Trigger full device data refresh
    
    This will:
    1. Test connectivity
    2. Update device status
    3. Retrieve current interface states
    4. Update metrics in database
    
    **Returns:**
    - Updated device information
    - Last update timestamp
    """
    service = DeviceConnectionService(db)
    
    # Test connectivity
    connectivity = service.test_connectivity(device_id)
    
    if not connectivity.get("reachable"):
        return {
            "success": False,
            "message": "Device is unreachable",
            "device_id": str(device_id)
        }
    
    # Get device info
    info_result = service.get_device_info(device_id)
    
    return {
        "success": True,
        "device_id": str(device_id),
        "connectivity": connectivity,
        "info": info_result,
        "message": "Device data refreshed successfully"
    }


# Batch operations

@router.post("/batch/connectivity")
async def batch_connectivity_test(
    device_ids: List[UUID] = Body(...),
    db: Session = Depends(get_db)
):
    """
    Test connectivity for multiple devices
    
    **Request Body:**
    ```json
    [
        "device-uuid-1",
        "device-uuid-2",
        "device-uuid-3"
    ]
    ```
    
    **Returns:**
    - Array of connectivity results
    """
    service = DeviceConnectionService(db)
    results = []
    
    for device_id in device_ids:
        result = service.test_connectivity(device_id)
        results.append({
            "device_id": str(device_id),
            **result
        })
    
    return {"results": results}


@router.post("/batch/refresh")
async def batch_refresh_devices(
    device_ids: List[UUID] = Body(...),
    db: Session = Depends(get_db)
):
    """
    Refresh data for multiple devices
    
    **Warning:** This may take time for large batches
    **Recommendation:** Use Celery task for async processing
    
    **Returns:**
    - Status for each device
    """
    service = DeviceConnectionService(db)
    results = []
    
    for device_id in device_ids:
        try:
            result = service.get_device_info(device_id)
            results.append({
                "device_id": str(device_id),
                "success": result.get("success", False),
                "message": "Refreshed" if result.get("success") else result.get("error")
            })
        except Exception as e:
            results.append({
                "device_id": str(device_id),
                "success": False,
                "message": str(e)
            })
    
    return {"results": results}
