"""
Metrics API endpoints for historical and real-time metrics
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, and_
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta

from app.db.session import get_db
from app.db.models.device import Device
from app.db.models.metric import DeviceMetric

router = APIRouter()


@router.get("/{device_id}/history")
async def get_device_metrics_history(
    device_id: UUID,
    metric_type: Optional[str] = Query(None, description="Filter by metric type (e.g., 'bandwidth_in', 'cpu', 'memory')"),
    hours: int = Query(24, description="Number of hours of history to retrieve"),
    interval_minutes: int = Query(5, description="Time bucket interval in minutes for aggregation"),
    db: Session = Depends(get_db)
):
    """
    Get historical metrics for a device with time-series aggregation
    
    **Parameters:**
    - device_id: UUID of the device
    - metric_type: Optional filter by specific metric type
    - hours: Number of hours of history (default: 24)
    - interval_minutes: Aggregation interval in minutes (default: 5)
    
    **Returns:**
    - Time-series data with aggregated metrics (avg, min, max)
    - Suitable for graphing and trend analysis
    
    **Example:**
    ```
    GET /api/v1/metrics/{device_id}/history?metric_type=bandwidth_in&hours=24&interval_minutes=5
    ```
    """
    # Verify device exists
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Calculate time range
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Build query
    query = db.query(
        DeviceMetric.metric_type,
        func.date_trunc('minute', DeviceMetric.time).label('time_bucket'),
        func.avg(DeviceMetric.value).label('avg_value'),
        func.min(DeviceMetric.value).label('min_value'),
        func.max(DeviceMetric.value).label('max_value'),
        func.count(DeviceMetric.value).label('sample_count'),
        DeviceMetric.unit
    ).filter(
        and_(
            DeviceMetric.device_id == device_id,
            DeviceMetric.time >= start_time,
            DeviceMetric.time <= end_time
        )
    )
    
    # Filter by metric type if specified
    if metric_type:
        query = query.filter(DeviceMetric.metric_type == metric_type)
    
    # Group by time bucket and metric type
    query = query.group_by(
        DeviceMetric.metric_type,
        'time_bucket',
        DeviceMetric.unit
    ).order_by('time_bucket', DeviceMetric.metric_type)
    
    results = query.all()
    
    # Format results
    metrics_data = {}
    for row in results:
        metric_name = row.metric_type
        if metric_name not in metrics_data:
            metrics_data[metric_name] = {
                "metric_type": metric_name,
                "unit": row.unit,
                "data_points": []
            }
        
        metrics_data[metric_name]["data_points"].append({
            "timestamp": row.time_bucket.isoformat(),
            "avg": float(row.avg_value) if row.avg_value else 0,
            "min": float(row.min_value) if row.min_value else 0,
            "max": float(row.max_value) if row.max_value else 0,
            "samples": row.sample_count
        })
    
    return {
        "device_id": str(device_id),
        "device_hostname": device.hostname,
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "interval_minutes": interval_minutes,
        "metrics": list(metrics_data.values())
    }


@router.get("/{device_id}/realtime")
async def get_device_metrics_realtime(
    device_id: UUID,
    metric_type: Optional[str] = Query(None, description="Filter by metric type"),
    db: Session = Depends(get_db)
):
    """
    Get the latest real-time metrics for a device
    
    Returns the most recent metric values collected within the last 5 minutes.
    Useful for dashboards and real-time monitoring displays.
    
    **Parameters:**
    - device_id: UUID of the device
    - metric_type: Optional filter by specific metric type
    
    **Returns:**
    - Latest metric values with timestamps
    - Collection time information
    """
    # Verify device exists
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Get metrics from last 5 minutes
    cutoff_time = datetime.utcnow() - timedelta(minutes=5)
    
    # Subquery to get latest metric per type
    subquery = db.query(
        DeviceMetric.metric_type,
        func.max(DeviceMetric.time).label('latest_time')
    ).filter(
        and_(
            DeviceMetric.device_id == device_id,
            DeviceMetric.time >= cutoff_time
        )
    ).group_by(DeviceMetric.metric_type).subquery()
    
    # Get the actual metric records
    query = db.query(DeviceMetric).join(
        subquery,
        and_(
            DeviceMetric.metric_type == subquery.c.metric_type,
            DeviceMetric.time == subquery.c.latest_time
        )
    ).filter(DeviceMetric.device_id == device_id)
    
    # Filter by metric type if specified
    if metric_type:
        query = query.filter(DeviceMetric.metric_type == metric_type)
    
    metrics = query.all()
    
    # Format results
    metrics_list = []
    for metric in metrics:
        metrics_list.append({
            "metric_type": metric.metric_type,
            "value": float(metric.value),
            "unit": metric.unit,
            "timestamp": metric.time.isoformat(),
            "age_seconds": (datetime.utcnow() - metric.time).total_seconds()
        })
    
    return {
        "device_id": str(device_id),
        "device_hostname": device.hostname,
        "device_status": device.status,
        "collection_time": datetime.utcnow().isoformat(),
        "metrics": metrics_list,
        "metrics_count": len(metrics_list)
    }


@router.get("/{device_id}/interfaces")
async def get_interface_metrics(
    device_id: UUID,
    interface_name: Optional[str] = Query(None, description="Filter by interface name"),
    hours: int = Query(1, description="Number of hours of history"),
    db: Session = Depends(get_db)
):
    """
    Get interface-specific metrics (bandwidth, packets, errors)
    
    Returns metrics for all interfaces or a specific interface.
    Focused on network interface statistics.
    
    **Parameters:**
    - device_id: UUID of the device
    - interface_name: Optional specific interface name
    - hours: Number of hours of history (default: 1)
    """
    # Verify device exists
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Calculate time range
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Get interface-related metrics
    interface_metric_types = ['bandwidth_in', 'bandwidth_out', 'packets_in', 'packets_out', 'errors']
    
    query = db.query(DeviceMetric).filter(
        and_(
            DeviceMetric.device_id == device_id,
            DeviceMetric.metric_type.in_(interface_metric_types),
            DeviceMetric.time >= start_time,
            DeviceMetric.time <= end_time
        )
    ).order_by(DeviceMetric.time.desc())
    
    metrics = query.all()
    
    # Group by metric type
    metrics_by_type = {}
    for metric in metrics:
        metric_type = metric.metric_type
        if metric_type not in metrics_by_type:
            metrics_by_type[metric_type] = []
        
        metrics_by_type[metric_type].append({
            "value": float(metric.value),
            "unit": metric.unit,
            "timestamp": metric.time.isoformat()
        })
    
    return {
        "device_id": str(device_id),
        "device_hostname": device.hostname,
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "metrics": metrics_by_type
    }


@router.get("/aggregate")
async def get_network_aggregate_metrics(
    metric_type: str = Query(..., description="Metric type to aggregate (e.g., 'bandwidth_in')"),
    hours: int = Query(1, description="Number of hours to aggregate"),
    db: Session = Depends(get_db)
):
    """
    Get network-wide aggregated metrics across all devices
    
    Useful for getting total network bandwidth, average CPU across all devices, etc.
    
    **Parameters:**
    - metric_type: Type of metric to aggregate
    - hours: Number of hours to include in aggregation
    
    **Returns:**
    - Aggregated statistics (sum, avg, min, max) across all devices
    - Per-device breakdown
    """
    # Calculate time range
    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=hours)
    
    # Get aggregate statistics
    aggregate = db.query(
        func.sum(DeviceMetric.value).label('total'),
        func.avg(DeviceMetric.value).label('average'),
        func.min(DeviceMetric.value).label('minimum'),
        func.max(DeviceMetric.value).label('maximum'),
        func.count(DeviceMetric.device_id.distinct()).label('device_count'),
        func.count(DeviceMetric.value).label('sample_count')
    ).filter(
        and_(
            DeviceMetric.metric_type == metric_type,
            DeviceMetric.time >= start_time,
            DeviceMetric.time <= end_time
        )
    ).first()
    
    # Get per-device breakdown
    per_device = db.query(
        Device.id,
        Device.hostname,
        Device.device_type,
        func.avg(DeviceMetric.value).label('avg_value'),
        func.max(DeviceMetric.value).label('max_value'),
        DeviceMetric.unit
    ).join(
        DeviceMetric, Device.id == DeviceMetric.device_id
    ).filter(
        and_(
            DeviceMetric.metric_type == metric_type,
            DeviceMetric.time >= start_time,
            DeviceMetric.time <= end_time
        )
    ).group_by(
        Device.id,
        Device.hostname,
        Device.device_type,
        DeviceMetric.unit
    ).order_by(func.avg(DeviceMetric.value).desc()).all()
    
    # Format per-device results
    devices = []
    for row in per_device:
        devices.append({
            "device_id": str(row.id),
            "hostname": row.hostname,
            "device_type": row.device_type,
            "avg_value": float(row.avg_value) if row.avg_value else 0,
            "max_value": float(row.max_value) if row.max_value else 0,
            "unit": row.unit
        })
    
    return {
        "metric_type": metric_type,
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
            "hours": hours
        },
        "aggregate": {
            "total": float(aggregate.total) if aggregate.total else 0,
            "average": float(aggregate.average) if aggregate.average else 0,
            "minimum": float(aggregate.minimum) if aggregate.minimum else 0,
            "maximum": float(aggregate.maximum) if aggregate.maximum else 0,
            "device_count": aggregate.device_count or 0,
            "sample_count": aggregate.sample_count or 0
        },
        "devices": devices
    }


@router.delete("/{device_id}/history")
async def delete_device_metrics(
    device_id: UUID,
    older_than_days: int = Query(30, description="Delete metrics older than this many days"),
    db: Session = Depends(get_db)
):
    """
    Delete old metrics for a device (cleanup)
    
    **Parameters:**
    - device_id: UUID of the device
    - older_than_days: Delete metrics older than this many days (default: 30)
    
    **Returns:**
    - Number of metrics deleted
    """
    # Verify device exists
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    
    # Calculate cutoff time
    cutoff_time = datetime.utcnow() - timedelta(days=older_than_days)
    
    # Delete old metrics
    deleted_count = db.query(DeviceMetric).filter(
        and_(
            DeviceMetric.device_id == device_id,
            DeviceMetric.time < cutoff_time
        )
    ).delete()
    
    db.commit()
    
    return {
        "device_id": str(device_id),
        "deleted_count": deleted_count,
        "cutoff_date": cutoff_time.isoformat()
    }
