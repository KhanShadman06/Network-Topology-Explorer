"""
Flow Analysis API Endpoints

Provides REST API for querying and analyzing NetFlow/sFlow data:
- Top talkers (highest bandwidth consumers)
- Per-device traffic analysis
- Protocol distribution
- Interface breakdown
- Conversation analysis
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, and_, or_, desc
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta

from app.db.session import get_db
from app.db.models.device import Device
from app.db.models.flow_record import FlowRecord, FlowSummary

router = APIRouter()


@router.get("/top-talkers")
async def get_top_talkers(
    limit: int = Query(10, description="Number of top talkers to return"),
    hours: int = Query(1, description="Time range in hours"),
    direction: str = Query("both", description="Traffic direction: 'src', 'dst', or 'both'"),
    device_id: Optional[UUID] = Query(None, description="Filter by specific device"),
    db: Session = Depends(get_db)
):
    """
    Get top talkers (devices/IPs with highest traffic)
    
    Returns the highest bandwidth consumers over the specified time period.
    Useful for identifying heavy users or potential issues.
    
    **Parameters:**
    - limit: Number of results (default: 10)
    - hours: Time range to analyze (default: 1 hour)
    - direction: 'src' (sending), 'dst' (receiving), or 'both' (combined)
    - device_id: Optional - filter flows from specific switch/router
    
    **Returns:**
    - List of IPs with total bytes, packets, and bandwidth
    """
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Base query
    query = db.query(
        FlowRecord.src_ip.label('ip'),
        func.sum(FlowRecord.bytes).label('total_bytes'),
        func.sum(FlowRecord.packets).label('total_packets'),
        func.count(FlowRecord.id).label('flow_count')
    ).filter(
        and_(
            FlowRecord.timestamp >= start_time,
            FlowRecord.timestamp <= end_time
        )
    )
    
    # Apply device filter
    if device_id:
        query = query.filter(FlowRecord.device_id == device_id)
    
    # Handle direction
    if direction == "src":
        query = query.group_by(FlowRecord.src_ip)
    elif direction == "dst":
        query = query.with_entities(
            FlowRecord.dst_ip.label('ip'),
            func.sum(FlowRecord.bytes).label('total_bytes'),
            func.sum(FlowRecord.packets).label('total_packets'),
            func.count(FlowRecord.id).label('flow_count')
        ).group_by(FlowRecord.dst_ip)
    else:  # both
        # Union of src and dst
        src_query = query.group_by(FlowRecord.src_ip).subquery()
        dst_query = db.query(
            FlowRecord.dst_ip.label('ip'),
            func.sum(FlowRecord.bytes).label('total_bytes'),
            func.sum(FlowRecord.packets).label('total_packets'),
            func.count(FlowRecord.id).label('flow_count')
        ).filter(
            and_(
                FlowRecord.timestamp >= start_time,
                FlowRecord.timestamp <= end_time,
                FlowRecord.device_id == device_id if device_id else True
            )
        ).group_by(FlowRecord.dst_ip).subquery()
        
        # Combine and aggregate
        query = db.query(
            func.coalesce(src_query.c.ip, dst_query.c.ip).label('ip'),
            (func.coalesce(src_query.c.total_bytes, 0) + func.coalesce(dst_query.c.total_bytes, 0)).label('total_bytes'),
            (func.coalesce(src_query.c.total_packets, 0) + func.coalesce(dst_query.c.total_packets, 0)).label('total_packets'),
            (func.coalesce(src_query.c.flow_count, 0) + func.coalesce(dst_query.c.flow_count, 0)).label('flow_count')
        ).select_from(src_query).outerjoin(dst_query, src_query.c.ip == dst_query.c.ip)
    
    # Order by bytes and limit
    results = query.order_by(desc('total_bytes')).limit(limit).all()
    
    # Calculate bandwidth (average bps over time period)
    duration_seconds = hours * 3600
    
    top_talkers = []
    for row in results:
        avg_bps = (row.total_bytes * 8) / duration_seconds if duration_seconds > 0 else 0
        top_talkers.append({
            "ip_address": str(row.ip),  # Changed from "ip" to match frontend
            "total_bytes": row.total_bytes,
            "total_packets": row.total_packets,
            "flow_count": row.flow_count,
            "avg_bps": round(avg_bps, 2),
            "bandwidth_mbps": round(avg_bps / 1_000_000, 2),  # Changed from "avg_mbps" to match frontend
            "direction": direction  # Added direction field
        })
    
    return {
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "direction": direction,
        "talkers": top_talkers,  # Changed from "top_talkers" to match frontend
        "count": len(top_talkers)
    }


@router.get("/device/{ip}")
async def get_device_traffic(
    ip: str,
    hours: int = Query(1, description="Time range in hours"),
    db: Session = Depends(get_db)
):
    """
    Get all traffic for a specific device/IP address
    
    Shows all flows involving the specified IP (both source and destination).
    Essential for troubleshooting specific customer or device issues.
    
    **Parameters:**
    - ip: IP address to query
    - hours: Time range (default: 1 hour)
    
    **Returns:**
    - Traffic statistics and flow details
    """
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Query flows where IP is either source or destination
    flows = db.query(FlowRecord).filter(
        and_(
            or_(
                FlowRecord.src_ip == ip,
                FlowRecord.dst_ip == ip
            ),
            FlowRecord.timestamp >= start_time,
            FlowRecord.timestamp <= end_time
        )
    ).order_by(FlowRecord.timestamp.desc()).limit(1000).all()
    
    # Calculate statistics
    total_bytes_sent = sum(f.bytes for f in flows if str(f.src_ip) == ip)
    total_bytes_received = sum(f.bytes for f in flows if str(f.dst_ip) == ip)
    total_packets_sent = sum(f.packets for f in flows if str(f.src_ip) == ip)
    total_packets_received = sum(f.packets for f in flows if str(f.dst_ip) == ip)
    
    # Protocol breakdown
    protocol_stats = {}
    for flow in flows:
        proto = flow.protocol or 'Unknown'
        if proto not in protocol_stats:
            protocol_stats[proto] = {'bytes': 0, 'packets': 0, 'flows': 0}
        protocol_stats[proto]['bytes'] += flow.bytes
        protocol_stats[proto]['packets'] += flow.packets
        protocol_stats[proto]['flows'] += 1
    
    # Top conversations (peers)
    conversations = {}
    for flow in flows:
        peer_ip = str(flow.dst_ip) if str(flow.src_ip) == ip else str(flow.src_ip)
        if peer_ip not in conversations:
            conversations[peer_ip] = {'bytes': 0, 'packets': 0, 'flows': 0}
        conversations[peer_ip]['bytes'] += flow.bytes
        conversations[peer_ip]['packets'] += flow.packets
        conversations[peer_ip]['flows'] += 1
    
    # Sort conversations by bytes
    top_conversations = sorted(
        [{'ip': k, **v} for k, v in conversations.items()],
        key=lambda x: x['bytes'],
        reverse=True
    )[:10]
    
    duration_seconds = hours * 3600
    avg_bps_sent = (total_bytes_sent * 8) / duration_seconds if duration_seconds > 0 else 0
    avg_bps_received = (total_bytes_received * 8) / duration_seconds if duration_seconds > 0 else 0
    
    return {
        "ip": ip,
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "statistics": {
            "total_bytes_sent": total_bytes_sent,
            "total_bytes_received": total_bytes_received,
            "total_packets_sent": total_packets_sent,
            "total_packets_received": total_packets_received,
            "avg_mbps_sent": round(avg_bps_sent / 1_000_000, 2),
            "avg_mbps_received": round(avg_bps_received / 1_000_000, 2),
            "flow_count": len(flows)
        },
        "protocol_breakdown": protocol_stats,
        "top_conversations": top_conversations
    }


@router.get("/interface/{device_id}/{interface}")
async def get_interface_traffic(
    device_id: UUID,
    interface: str,
    hours: int = Query(1, description="Time range in hours"),
    db: Session = Depends(get_db)
):
    """
    Get traffic breakdown for a specific interface on a device
    
    Shows all traffic flowing through a switch port or router interface.
    Essential for capacity planning and troubleshooting.
    
    **Parameters:**
    - device_id: UUID of the device
    - interface: Interface name (e.g., "Gi0/1")
    - hours: Time range (default: 1 hour)
    """
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Query flows on this interface (input or output)
    flows = db.query(FlowRecord).filter(
        and_(
            FlowRecord.device_id == device_id,
            or_(
                FlowRecord.input_interface == interface,
                FlowRecord.output_interface == interface
            ),
            FlowRecord.timestamp >= start_time,
            FlowRecord.timestamp <= end_time
        )
    ).all()
    
    if not flows:
        return {
            "device_id": str(device_id),
            "interface": interface,
            "message": "No flow data for this interface",
            "flows": 0
        }
    
    # Per-IP breakdown
    ip_stats = {}
    for flow in flows:
        # Determine if traffic is incoming or outgoing
        if flow.input_interface == interface:
            ip = str(flow.src_ip)
            direction = 'incoming'
        else:
            ip = str(flow.dst_ip)
            direction = 'outgoing'
        
        if ip not in ip_stats:
            ip_stats[ip] = {'bytes': 0, 'packets': 0, 'flows': 0}
        ip_stats[ip]['bytes'] += flow.bytes
        ip_stats[ip]['packets'] += flow.packets
        ip_stats[ip]['flows'] += 1
    
    # Sort by bytes
    top_ips = sorted(
        [{'ip': k, **v} for k, v in ip_stats.items()],
        key=lambda x: x['bytes'],
        reverse=True
    )[:20]
    
    total_bytes = sum(f.bytes for f in flows)
    total_packets = sum(f.packets for f in flows)
    
    return {
        "device_id": str(device_id),
        "interface": interface,
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "statistics": {
            "total_bytes": total_bytes,
            "total_packets": total_packets,
            "flow_count": len(flows),
            "unique_ips": len(ip_stats)
        },
        "top_ips": top_ips
    }


@router.get("/protocols")
async def get_protocol_distribution(
    hours: int = Query(1, description="Time range in hours"),
    device_id: Optional[UUID] = Query(None, description="Filter by device"),
    db: Session = Depends(get_db)
):
    """
    Get protocol distribution (TCP, UDP, ICMP, etc.)
    
    Shows what types of traffic are flowing through the network.
    
    **Parameters:**
    - hours: Time range (default: 1 hour)
    - device_id: Optional device filter
    """
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    query = db.query(
        FlowRecord.protocol,
        FlowRecord.protocol_number,
        func.sum(FlowRecord.bytes).label('total_bytes'),
        func.sum(FlowRecord.packets).label('total_packets'),
        func.count(FlowRecord.id).label('flow_count')
    ).filter(
        and_(
            FlowRecord.timestamp >= start_time,
            FlowRecord.timestamp <= end_time
        )
    )
    
    if device_id:
        query = query.filter(FlowRecord.device_id == device_id)
    
    results = query.group_by(FlowRecord.protocol, FlowRecord.protocol_number).order_by(desc('total_bytes')).all()
    
    total_bytes = sum(r.total_bytes for r in results)
    
    protocols = []
    for row in results:
        percentage = (row.total_bytes / total_bytes * 100) if total_bytes > 0 else 0
        protocols.append({
            "protocol": row.protocol or "Unknown",
            "protocol_number": row.protocol_number or 0,
            "total_bytes": row.total_bytes,
            "total_packets": row.total_packets,
            "flow_count": row.flow_count,
            "percentage": round(percentage, 2)
        })
    
    return {
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "protocols": protocols,
        "total_bytes": total_bytes
    }


@router.get("/conversations")
async def get_top_conversations(
    limit: int = Query(10, description="Number of conversations to return"),
    hours: int = Query(1, description="Time range in hours"),
    device_id: Optional[UUID] = Query(None, description="Filter by device"),
    db: Session = Depends(get_db)
):
    """
    Get top conversations (IP to IP traffic flows)
    
    Shows the busiest communication pairs in the network.
    
    **Parameters:**
    - limit: Number of conversations (default: 10)
    - hours: Time range (default: 1 hour)
    - device_id: Optional device filter
    """
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    query = db.query(
        FlowRecord.src_ip,
        FlowRecord.dst_ip,
        func.sum(FlowRecord.bytes).label('total_bytes'),
        func.sum(FlowRecord.packets).label('total_packets'),
        func.count(FlowRecord.id).label('flow_count')
    ).filter(
        and_(
            FlowRecord.timestamp >= start_time,
            FlowRecord.timestamp <= end_time
        )
    )
    
    if device_id:
        query = query.filter(FlowRecord.device_id == device_id)
    
    results = query.group_by(
        FlowRecord.src_ip,
        FlowRecord.dst_ip
    ).order_by(desc('total_bytes')).limit(limit).all()
    
    conversations = []
    for row in results:
        # Get protocols for this conversation pair
        protocols_query = db.query(FlowRecord.protocol).filter(
            and_(
                FlowRecord.src_ip == row.src_ip,
                FlowRecord.dst_ip == row.dst_ip,
                FlowRecord.timestamp >= start_time,
                FlowRecord.timestamp <= end_time
            )
        ).distinct().all()
        
        protocols_list = [p.protocol for p in protocols_query if p.protocol]
        
        conversations.append({
            "source_ip": str(row.src_ip),  # Changed from src_ip to match frontend
            "destination_ip": str(row.dst_ip),  # Changed from dst_ip to match frontend
            "protocols": protocols_list if protocols_list else ["Unknown"],  # Changed to array
            "total_bytes": row.total_bytes,
            "total_packets": row.total_packets,
            "flow_count": row.flow_count
        })
    
    return {
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "conversations": conversations,
        "count": len(conversations)
    }


@router.get("/stats")
async def get_flow_stats(
    db: Session = Depends(get_db)
):
    """
    Get flow collector statistics
    
    Returns overall statistics about collected flows.
    """
    # Last 24 hours stats
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=24)
    
    total_flows = db.query(func.count(FlowRecord.id)).filter(
        FlowRecord.timestamp >= start_time
    ).scalar()
    
    total_bytes = db.query(func.sum(FlowRecord.bytes)).filter(
        FlowRecord.timestamp >= start_time
    ).scalar() or 0
    
    unique_src_ips = db.query(func.count(func.distinct(FlowRecord.src_ip))).filter(
        FlowRecord.timestamp >= start_time
    ).scalar()
    
    unique_dst_ips = db.query(func.count(func.distinct(FlowRecord.dst_ip))).filter(
        FlowRecord.timestamp >= start_time
    ).scalar()
    
    devices_with_flows = db.query(func.count(func.distinct(FlowRecord.device_id))).filter(
        FlowRecord.timestamp >= start_time
    ).scalar()
    
    return {
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": 24
        },
        "statistics": {
            "total_flows": total_flows,
            "total_bytes": total_bytes,
            "total_packets": 0,  # Added to match frontend interface
            "total_gb": round(total_bytes / 1_000_000_000, 2),
            "unique_source_ips": unique_src_ips,  # Changed from unique_src_ips
            "unique_destination_ips": unique_dst_ips,  # Changed from unique_dst_ips
            "devices_exporting_flows": devices_with_flows  # Changed from devices_exporting
        }
    }


@router.delete("/cleanup")
async def cleanup_old_flows(
    days: int = Query(7, description="Delete flows older than this many days"),
    db: Session = Depends(get_db)
):
    """
    Clean up old flow records to save space
    
    **Parameters:**
    - days: Delete flows older than this (default: 7 days)
    """
    cutoff_time = datetime.utcnow() - timedelta(days=days)
    
    deleted_count = db.query(FlowRecord).filter(
        FlowRecord.timestamp < cutoff_time
    ).delete()
    
    db.commit()
    
    return {
        "deleted_count": deleted_count,
        "cutoff_date": cutoff_time.isoformat(),
        "days": days
    }
