"""
OLT/ONU API Endpoints

Provides REST API for managing fiber optic equipment:
- OLT (Optical Line Terminal) devices
- PON (Passive Optical Network) interfaces
- ONU (Optical Network Unit) customer equipment
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import List, Optional
from uuid import UUID
from datetime import datetime

from app.db.session import get_db
from app.db.models.olt_onu import OLT, PONInterface, ONU, PONTechnology, ONUState
from app.db.models.device import Device

router = APIRouter()


# ============================================================================
# OLT Endpoints
# ============================================================================

@router.get("/olts")
async def list_olts(
    vendor: Optional[str] = Query(None, description="Filter by vendor"),
    pon_technology: Optional[PONTechnology] = Query(None, description="Filter by PON technology"),
    db: Session = Depends(get_db)
):
    """
    List all OLT devices
    
    Returns all Optical Line Terminals with their current status and capacity.
    
    **Query Parameters:**
    - vendor: Filter by vendor (Huawei, ZTE, FiberHome, etc.)
    - pon_technology: Filter by technology (GPON, EPON, XG_PON, etc.)
    
    **Returns:**
    - List of OLTs with device details
    """
    query = db.query(OLT).join(Device)
    
    if vendor:
        query = query.filter(OLT.vendor.ilike(f"%{vendor}%"))
    
    if pon_technology:
        query = query.filter(OLT.pon_technology == pon_technology)
    
    olts = query.all()
    
    result = []
    for olt in olts:
        result.append({
            "id": str(olt.id),
            "device_id": str(olt.device_id),
            "vendor": olt.vendor,
            "model": olt.model,
            "firmware_version": olt.firmware_version,
            "serial_number": olt.serial_number,
            "pon_technology": olt.pon_technology.value if olt.pon_technology else None,
            "max_pon_ports": olt.max_pon_ports,
            "active_pon_ports": olt.active_pon_ports,
            "max_onus_per_port": olt.max_onus_per_port,
            "total_onus_supported": olt.total_onus_supported,
            "current_onu_count": olt.current_onu_count,
            "management_vlan": olt.management_vlan,
            "location": olt.location,
            "created_at": olt.created_at.isoformat() if olt.created_at else None,
            "updated_at": olt.updated_at.isoformat() if olt.updated_at else None,
            # Include device info
            "device": {
                "hostname": olt.device.hostname,
                "ip_address": str(olt.device.ip_address),
                "status": olt.device.status,
            } if olt.device else None
        })
    
    return {
        "olts": result,
        "total": len(result)
    }


@router.get("/olts/{olt_id}")
async def get_olt(
    olt_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific OLT
    
    **Parameters:**
    - olt_id: UUID of the OLT
    
    **Returns:**
    - Complete OLT details including device information
    """
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    return {
        "id": str(olt.id),
        "device_id": str(olt.device_id),
        "vendor": olt.vendor,
        "model": olt.model,
        "firmware_version": olt.firmware_version,
        "serial_number": olt.serial_number,
        "pon_technology": olt.pon_technology.value if olt.pon_technology else None,
        "max_pon_ports": olt.max_pon_ports,
        "active_pon_ports": olt.active_pon_ports,
        "max_onus_per_port": olt.max_onus_per_port,
        "total_onus_supported": olt.total_onus_supported,
        "current_onu_count": olt.current_onu_count,
        "vendor_oid_prefix": olt.vendor_oid_prefix,
        "management_vlan": olt.management_vlan,
        "nms_ip": olt.nms_ip,
        "location": olt.location,
        "notes": olt.notes,
        "created_at": olt.created_at.isoformat() if olt.created_at else None,
        "updated_at": olt.updated_at.isoformat() if olt.updated_at else None,
        "device": {
            "id": str(olt.device.id),
            "hostname": olt.device.hostname,
            "ip_address": str(olt.device.ip_address),
            "device_type": olt.device.device_type,
            "status": olt.device.status,
            "location": olt.device.location,
        } if olt.device else None
    }


@router.post("/olts")
async def create_olt(
    device_id: UUID,
    vendor: str,
    model: str,
    serial_number: str,
    pon_technology: PONTechnology,
    firmware_version: Optional[str] = None,
    max_pon_ports: Optional[int] = None,
    max_onus_per_port: Optional[int] = 128,
    vendor_oid_prefix: Optional[str] = None,
    management_vlan: Optional[int] = None,
    location: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Create a new OLT device
    
    **Required:**
    - device_id: Link to existing device
    - vendor: Equipment vendor (Huawei, ZTE, FiberHome, etc.)
    - model: Model number
    - serial_number: Unique serial number
    - pon_technology: GPON, EPON, XG_PON, XGS_PON, or NG_PON2
    
    **Returns:**
    - Created OLT details
    """
    # Check if device exists
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Check if OLT already exists for this device
    existing = db.query(OLT).filter(OLT.device_id == device_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="OLT already exists for this device")
    
    # Check serial number uniqueness
    if serial_number:
        existing_sn = db.query(OLT).filter(OLT.serial_number == serial_number).first()
        if existing_sn:
            raise HTTPException(status_code=400, detail="Serial number already exists")
    
    # Calculate total capacity
    total_capacity = (max_pon_ports or 0) * (max_onus_per_port or 128)
    
    olt = OLT(
        device_id=device_id,
        vendor=vendor,
        model=model,
        firmware_version=firmware_version,
        serial_number=serial_number,
        pon_technology=pon_technology,
        max_pon_ports=max_pon_ports,
        active_pon_ports=0,
        max_onus_per_port=max_onus_per_port,
        total_onus_supported=total_capacity,
        current_onu_count=0,
        vendor_oid_prefix=vendor_oid_prefix,
        management_vlan=management_vlan,
        location=location,
        notes=notes
    )
    
    db.add(olt)
    db.commit()
    db.refresh(olt)
    
    return {
        "id": str(olt.id),
        "message": "OLT created successfully",
        "olt": {
            "id": str(olt.id),
            "vendor": olt.vendor,
            "model": olt.model,
            "serial_number": olt.serial_number,
            "pon_technology": olt.pon_technology.value
        }
    }


@router.put("/olts/{olt_id}")
async def update_olt(
    olt_id: UUID,
    firmware_version: Optional[str] = None,
    max_pon_ports: Optional[int] = None,
    active_pon_ports: Optional[int] = None,
    management_vlan: Optional[int] = None,
    nms_ip: Optional[str] = None,
    location: Optional[str] = None,
    notes: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Update OLT information
    
    **Parameters:**
    - olt_id: UUID of the OLT to update
    - All fields are optional
    
    **Returns:**
    - Updated OLT details
    """
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    if firmware_version is not None:
        olt.firmware_version = firmware_version
    if max_pon_ports is not None:
        olt.max_pon_ports = max_pon_ports
        # Recalculate total capacity
        olt.total_onus_supported = max_pon_ports * (olt.max_onus_per_port or 128)
    if active_pon_ports is not None:
        olt.active_pon_ports = active_pon_ports
    if management_vlan is not None:
        olt.management_vlan = management_vlan
    if nms_ip is not None:
        olt.nms_ip = nms_ip
    if location is not None:
        olt.location = location
    if notes is not None:
        olt.notes = notes
    
    olt.updated_at = datetime.utcnow()
    
    db.commit()
    db.refresh(olt)
    
    return {
        "message": "OLT updated successfully",
        "id": str(olt.id)
    }


@router.delete("/olts/{olt_id}")
async def delete_olt(
    olt_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Delete an OLT device
    
    **Warning:** This will also delete all associated PON interfaces and ONUs.
    
    **Parameters:**
    - olt_id: UUID of the OLT to delete
    """
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    db.delete(olt)
    db.commit()
    
    return {
        "message": "OLT deleted successfully",
        "id": str(olt_id)
    }


# ============================================================================
# PON Interface Endpoints
# ============================================================================

@router.get("/olts/{olt_id}/pon-interfaces")
async def list_pon_interfaces(
    olt_id: UUID,
    status: Optional[str] = Query(None, description="Filter by operational status"),
    db: Session = Depends(get_db)
):
    """
    List all PON interfaces for an OLT
    
    **Parameters:**
    - olt_id: UUID of the OLT
    - status: Optional filter by oper_status (up, down)
    
    **Returns:**
    - List of PON interfaces with optical characteristics
    """
    # Verify OLT exists
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    query = db.query(PONInterface).filter(PONInterface.olt_id == olt_id)
    
    if status:
        query = query.filter(PONInterface.oper_status == status)
    
    interfaces = query.all()
    
    result = []
    for intf in interfaces:
        result.append({
            "id": str(intf.id),
            "interface_name": intf.interface_name,
            "interface_index": intf.interface_index,
            "port_number": intf.port_number,
            "slot_number": intf.slot_number,
            "admin_status": intf.admin_status,
            "oper_status": intf.oper_status,
            "tx_power_dbm": intf.tx_power_dbm,
            "rx_power_dbm": intf.rx_power_dbm,
            "temperature_celsius": intf.temperature_celsius,
            "voltage_volts": intf.voltage_volts,
            "bias_current_ma": intf.bias_current_ma,
            "pon_technology": intf.pon_technology.value if intf.pon_technology else None,
            "wavelength_nm": intf.wavelength_nm,
            "upstream_wavelength_nm": intf.upstream_wavelength_nm,
            "max_distance_km": intf.max_distance_km,
            "split_ratio": intf.split_ratio,
            "max_onus": intf.max_onus,
            "active_onus": intf.active_onus,
            "rx_bytes": intf.rx_bytes,
            "tx_bytes": intf.tx_bytes,
            "rx_packets": intf.rx_packets,
            "tx_packets": intf.tx_packets,
            "rx_errors": intf.rx_errors,
            "tx_errors": intf.tx_errors,
            "fec_corrected_bytes": intf.fec_corrected_bytes,
            "fec_uncorrectable_blocks": intf.fec_uncorrectable_blocks,
            "last_polled": intf.last_polled.isoformat() if intf.last_polled else None,
        })
    
    return {
        "pon_interfaces": result,
        "total": len(result)
    }


@router.get("/pon-interfaces/{interface_id}")
async def get_pon_interface(
    interface_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a PON interface
    
    **Parameters:**
    - interface_id: UUID of the PON interface
    """
    interface = db.query(PONInterface).filter(PONInterface.id == interface_id).first()
    
    if not interface:
        raise HTTPException(status_code=404, detail="PON interface not found")
    
    return {
        "id": str(interface.id),
        "olt_id": str(interface.olt_id),
        "interface_name": interface.interface_name,
        "interface_index": interface.interface_index,
        "port_number": interface.port_number,
        "slot_number": interface.slot_number,
        "admin_status": interface.admin_status,
        "oper_status": interface.oper_status,
        "tx_power_dbm": interface.tx_power_dbm,
        "rx_power_dbm": interface.rx_power_dbm,
        "temperature_celsius": interface.temperature_celsius,
        "voltage_volts": interface.voltage_volts,
        "bias_current_ma": interface.bias_current_ma,
        "pon_technology": interface.pon_technology.value if interface.pon_technology else None,
        "wavelength_nm": interface.wavelength_nm,
        "upstream_wavelength_nm": interface.upstream_wavelength_nm,
        "max_distance_km": interface.max_distance_km,
        "split_ratio": interface.split_ratio,
        "max_onus": interface.max_onus,
        "active_onus": interface.active_onus,
        "rx_bytes": interface.rx_bytes,
        "tx_bytes": interface.tx_bytes,
        "rx_packets": interface.rx_packets,
        "tx_packets": interface.tx_packets,
        "rx_errors": interface.rx_errors,
        "tx_errors": interface.tx_errors,
        "fec_corrected_bytes": interface.fec_corrected_bytes,
        "fec_uncorrectable_blocks": interface.fec_uncorrectable_blocks,
        "pvid": interface.pvid,
        "allowed_vlans": interface.allowed_vlans,
        "description": interface.description,
        "last_polled": interface.last_polled.isoformat() if interface.last_polled else None,
    }


@router.post("/olts/{olt_id}/pon-interfaces")
async def create_pon_interface(
    olt_id: UUID,
    interface_name: str,
    port_number: Optional[int] = None,
    slot_number: Optional[int] = None,
    pon_technology: Optional[PONTechnology] = None,
    split_ratio: str = "1:64",
    max_onus: int = 64,
    db: Session = Depends(get_db)
):
    """
    Create a new PON interface on an OLT
    
    **Required:**
    - olt_id: OLT device UUID
    - interface_name: Interface name (e.g., "GPON 0/1/1")
    
    **Returns:**
    - Created PON interface details
    """
    # Verify OLT exists
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    # Use OLT's technology if not specified
    if not pon_technology and olt.pon_technology:
        pon_technology = olt.pon_technology
    
    interface = PONInterface(
        olt_id=olt_id,
        interface_name=interface_name,
        port_number=port_number,
        slot_number=slot_number,
        admin_status="up",
        oper_status="down",
        pon_technology=pon_technology,
        split_ratio=split_ratio,
        max_onus=max_onus,
        active_onus=0
    )
    
    db.add(interface)
    
    # Update OLT active port count
    olt.active_pon_ports = (olt.active_pon_ports or 0) + 1
    
    db.commit()
    db.refresh(interface)
    
    return {
        "id": str(interface.id),
        "message": "PON interface created successfully",
        "interface": {
            "id": str(interface.id),
            "interface_name": interface.interface_name,
            "olt_id": str(interface.olt_id)
        }
    }


# ============================================================================
# ONU Endpoints
# ============================================================================

@router.get("/olts/{olt_id}/onus")
async def list_onus(
    olt_id: UUID,
    pon_interface_id: Optional[UUID] = Query(None, description="Filter by PON interface"),
    state: Optional[ONUState] = Query(None, description="Filter by ONU state"),
    customer_name: Optional[str] = Query(None, description="Search by customer name"),
    db: Session = Depends(get_db)
):
    """
    List all ONUs for an OLT
    
    **Parameters:**
    - olt_id: UUID of the OLT
    - pon_interface_id: Optional - filter by specific PON port
    - state: Optional - filter by ONU state (online, offline, los, etc.)
    - customer_name: Optional - search by customer name
    
    **Returns:**
    - List of ONUs with customer and optical data
    """
    # Verify OLT exists
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    query = db.query(ONU).filter(ONU.olt_id == olt_id)
    
    if pon_interface_id:
        query = query.filter(ONU.pon_interface_id == pon_interface_id)
    
    if state:
        query = query.filter(ONU.state == state)
    
    if customer_name:
        query = query.filter(ONU.customer_name.ilike(f"%{customer_name}%"))
    
    onus = query.all()
    
    result = []
    for onu in onus:
        result.append({
            "id": str(onu.id),
            "onu_id": onu.onu_id,
            "serial_number": onu.serial_number,
            "mac_address": onu.mac_address,
            "vendor_id": onu.vendor_id,
            "equipment_id": onu.equipment_id,
            "customer_name": onu.customer_name,
            "customer_id": onu.customer_id,
            "service_profile": onu.service_profile,
            "installation_address": onu.installation_address,
            "state": onu.state.value if onu.state else None,
            "rx_power_dbm": onu.rx_power_dbm,
            "tx_power_dbm": onu.tx_power_dbm,
            "distance_meters": onu.distance_meters,
            "rtt_microseconds": onu.rtt_microseconds,
            "max_bandwidth_upstream_mbps": onu.max_bandwidth_upstream_mbps,
            "max_bandwidth_downstream_mbps": onu.max_bandwidth_downstream_mbps,
            "cvlan": onu.cvlan,
            "svlan": onu.svlan,
            "firmware_version": onu.firmware_version,
            "uptime_seconds": onu.uptime_seconds,
            "first_seen": onu.first_seen.isoformat() if onu.first_seen else None,
            "last_seen": onu.last_seen.isoformat() if onu.last_seen else None,
        })
    
    return {
        "onus": result,
        "total": len(result)
    }


@router.get("/onus/{onu_id}")
async def get_onu(
    onu_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about an ONU
    
    **Parameters:**
    - onu_id: UUID of the ONU
    """
    onu = db.query(ONU).filter(ONU.id == onu_id).first()
    
    if not onu:
        raise HTTPException(status_code=404, detail="ONU not found")
    
    return {
        "id": str(onu.id),
        "olt_id": str(onu.olt_id),
        "pon_interface_id": str(onu.pon_interface_id),
        "onu_id": onu.onu_id,
        "serial_number": onu.serial_number,
        "mac_address": onu.mac_address,
        "vendor_id": onu.vendor_id,
        "equipment_id": onu.equipment_id,
        "customer_name": onu.customer_name,
        "customer_id": onu.customer_id,
        "service_profile": onu.service_profile,
        "installation_address": onu.installation_address,
        "state": onu.state.value if onu.state else None,
        "auth_method": onu.auth_method,
        "rx_power_dbm": onu.rx_power_dbm,
        "tx_power_dbm": onu.tx_power_dbm,
        "distance_meters": onu.distance_meters,
        "rtt_microseconds": onu.rtt_microseconds,
        "olt_rx_power_dbm": onu.olt_rx_power_dbm,
        "ber": onu.ber,
        "fec_corrected": onu.fec_corrected,
        "fec_uncorrectable": onu.fec_uncorrectable,
        "rx_bytes": onu.rx_bytes,
        "tx_bytes": onu.tx_bytes,
        "rx_packets": onu.rx_packets,
        "tx_packets": onu.tx_packets,
        "rx_errors": onu.rx_errors,
        "tx_errors": onu.tx_errors,
        "rx_drops": onu.rx_drops,
        "tx_drops": onu.tx_drops,
        "bandwidth_profile_upstream": onu.bandwidth_profile_upstream,
        "bandwidth_profile_downstream": onu.bandwidth_profile_downstream,
        "max_bandwidth_upstream_mbps": onu.max_bandwidth_upstream_mbps,
        "max_bandwidth_downstream_mbps": onu.max_bandwidth_downstream_mbps,
        "cvlan": onu.cvlan,
        "svlan": onu.svlan,
        "firmware_version": onu.firmware_version,
        "hardware_version": onu.hardware_version,
        "software_version": onu.software_version,
        "ethernet_ports": onu.ethernet_ports,
        "pots_ports": onu.pots_ports,
        "catv_ports": onu.catv_ports,
        "last_down_cause": onu.last_down_cause,
        "last_dying_gasp": onu.last_dying_gasp.isoformat() if onu.last_dying_gasp else None,
        "uptime_seconds": onu.uptime_seconds,
        "first_seen": onu.first_seen.isoformat() if onu.first_seen else None,
        "last_seen": onu.last_seen.isoformat() if onu.last_seen else None,
    }


@router.post("/olts/{olt_id}/onus")
async def create_onu(
    olt_id: UUID,
    pon_interface_id: UUID,
    onu_id: int,
    serial_number: str,
    customer_name: Optional[str] = None,
    customer_id: Optional[str] = None,
    installation_address: Optional[str] = None,
    service_profile: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Register a new ONU on an OLT
    
    **Required:**
    - olt_id: OLT device UUID
    - pon_interface_id: PON port UUID
    - onu_id: ONU ID (0-127 for GPON)
    - serial_number: Unique ONU serial number
    
    **Returns:**
    - Created ONU details
    """
    # Verify OLT and PON interface exist
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    pon = db.query(PONInterface).filter(PONInterface.id == pon_interface_id).first()
    if not pon:
        raise HTTPException(status_code=404, detail="PON interface not found")
    
    if pon.olt_id != olt_id:
        raise HTTPException(status_code=400, detail="PON interface does not belong to this OLT")
    
    # Check serial number uniqueness
    existing = db.query(ONU).filter(ONU.serial_number == serial_number).first()
    if existing:
        raise HTTPException(status_code=400, detail="Serial number already exists")
    
    # Check ONU ID uniqueness on this PON
    existing_id = db.query(ONU).filter(
        and_(
            ONU.pon_interface_id == pon_interface_id,
            ONU.onu_id == onu_id
        )
    ).first()
    if existing_id:
        raise HTTPException(status_code=400, detail=f"ONU ID {onu_id} already exists on this PON port")
    
    onu = ONU(
        olt_id=olt_id,
        pon_interface_id=pon_interface_id,
        onu_id=onu_id,
        serial_number=serial_number,
        customer_name=customer_name,
        customer_id=customer_id,
        installation_address=installation_address,
        service_profile=service_profile,
        state=ONUState.OFFLINE,
        first_seen=datetime.utcnow()
    )
    
    db.add(onu)
    
    # Update counts
    olt.current_onu_count = (olt.current_onu_count or 0) + 1
    pon.active_onus = (pon.active_onus or 0) + 1
    
    db.commit()
    db.refresh(onu)
    
    return {
        "id": str(onu.id),
        "message": "ONU registered successfully",
        "onu": {
            "id": str(onu.id),
            "onu_id": onu.onu_id,
            "serial_number": onu.serial_number,
            "customer_name": onu.customer_name
        }
    }


@router.put("/onus/{onu_id}")
async def update_onu(
    onu_id: UUID,
    state: Optional[ONUState] = None,
    customer_name: Optional[str] = None,
    rx_power_dbm: Optional[float] = None,
    tx_power_dbm: Optional[float] = None,
    distance_meters: Optional[float] = None,
    firmware_version: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Update ONU information
    
    **Parameters:**
    - onu_id: UUID of the ONU to update
    - All fields are optional
    """
    onu = db.query(ONU).filter(ONU.id == onu_id).first()
    
    if not onu:
        raise HTTPException(status_code=404, detail="ONU not found")
    
    if state is not None:
        onu.state = state
    if customer_name is not None:
        onu.customer_name = customer_name
    if rx_power_dbm is not None:
        onu.rx_power_dbm = rx_power_dbm
    if tx_power_dbm is not None:
        onu.tx_power_dbm = tx_power_dbm
    if distance_meters is not None:
        onu.distance_meters = distance_meters
    if firmware_version is not None:
        onu.firmware_version = firmware_version
    
    onu.last_seen = datetime.utcnow()
    
    db.commit()
    db.refresh(onu)
    
    return {
        "message": "ONU updated successfully",
        "id": str(onu.id)
    }


@router.delete("/onus/{onu_id}")
async def delete_onu(
    onu_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Delete/deregister an ONU
    
    **Parameters:**
    - onu_id: UUID of the ONU to delete
    """
    onu = db.query(ONU).filter(ONU.id == onu_id).first()
    
    if not onu:
        raise HTTPException(status_code=404, detail="ONU not found")
    
    # Get references before deletion
    olt_id = onu.olt_id
    pon_id = onu.pon_interface_id
    
    db.delete(onu)
    
    # Update counts
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    if olt:
        olt.current_onu_count = max((olt.current_onu_count or 1) - 1, 0)
    
    pon = db.query(PONInterface).filter(PONInterface.id == pon_id).first()
    if pon:
        pon.active_onus = max((pon.active_onus or 1) - 1, 0)
    
    db.commit()
    
    return {
        "message": "ONU deleted successfully",
        "id": str(onu_id)
    }


# ============================================================================
# Statistics & Monitoring
# ============================================================================

@router.get("/olts/{olt_id}/statistics")
async def get_olt_statistics(
    olt_id: UUID,
    db: Session = Depends(get_db)
):
    """
    Get comprehensive statistics for an OLT
    
    **Returns:**
    - ONU state distribution
    - PON port utilization
    - Optical power statistics
    - Traffic statistics
    """
    olt = db.query(OLT).filter(OLT.id == olt_id).first()
    if not olt:
        raise HTTPException(status_code=404, detail="OLT not found")
    
    # ONU states count
    onu_states = db.query(
        ONU.state,
        func.count(ONU.id).label('count')
    ).filter(ONU.olt_id == olt_id).group_by(ONU.state).all()
    
    state_dist = {state.value: count for state, count in onu_states}
    
    # PON port statistics
    pon_stats = db.query(
        func.count(PONInterface.id).label('total_ports'),
        func.sum(PONInterface.active_onus).label('total_active_onus'),
        func.avg(PONInterface.tx_power_dbm).label('avg_tx_power'),
        func.avg(PONInterface.rx_power_dbm).label('avg_rx_power'),
        func.avg(PONInterface.temperature_celsius).label('avg_temperature')
    ).filter(PONInterface.olt_id == olt_id).first()
    
    return {
        "olt_id": str(olt_id),
        "onu_states": state_dist,
        "pon_statistics": {
            "total_ports": pon_stats.total_ports or 0,
            "total_active_onus": int(pon_stats.total_active_onus or 0),
            "avg_tx_power_dbm": round(pon_stats.avg_tx_power or 0, 2),
            "avg_rx_power_dbm": round(pon_stats.avg_rx_power or 0, 2),
            "avg_temperature_celsius": round(pon_stats.avg_temperature or 0, 2)
        },
        "capacity": {
            "total_capacity": olt.total_onus_supported,
            "current_count": olt.current_onu_count,
            "utilization_percent": round((olt.current_onu_count / olt.total_onus_supported * 100) if olt.total_onus_supported > 0 else 0, 2)
        }
    }
