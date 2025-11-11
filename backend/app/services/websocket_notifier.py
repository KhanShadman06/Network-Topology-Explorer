"""
WebSocket Notification Service
Broadcasts real-time updates to connected clients
"""
import logging
import json
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class WebSocketNotifier:
    """Service to send notifications via WebSocket"""
    
    def __init__(self, connection_manager):
        self.manager = connection_manager
    
    async def notify_device_status_change(
        self,
        device_id: str,
        hostname: str,
        old_status: str,
        new_status: str
    ):
        """Notify clients about device status change"""
        message = {
            "type": "device_status_change",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "device_id": device_id,
                "hostname": hostname,
                "old_status": old_status,
                "new_status": new_status
            }
        }
        await self.manager.broadcast(message)
        logger.info(f"Broadcasted device status change: {hostname} {old_status} -> {new_status}")
    
    async def notify_device_discovered(
        self,
        device_id: str,
        hostname: str,
        ip_address: str,
        device_type: str
    ):
        """Notify clients about newly discovered device"""
        message = {
            "type": "device_discovered",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "device_id": device_id,
                "hostname": hostname,
                "ip_address": ip_address,
                "device_type": device_type
            }
        }
        await self.manager.broadcast(message)
        logger.info(f"Broadcasted device discovery: {hostname} ({ip_address})")
    
    async def notify_connection_created(
        self,
        connection_id: str,
        source_device_id: str,
        target_device_id: str,
        link_type: str
    ):
        """Notify clients about new connection"""
        message = {
            "type": "connection_created",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "connection_id": connection_id,
                "source_device_id": source_device_id,
                "target_device_id": target_device_id,
                "link_type": link_type
            }
        }
        await self.manager.broadcast(message)
        logger.info(f"Broadcasted connection creation: {source_device_id} -> {target_device_id}")
    
    async def notify_connection_status_change(
        self,
        connection_id: str,
        source_device_id: str,
        target_device_id: str,
        old_status: str,
        new_status: str
    ):
        """Notify clients about connection status change"""
        message = {
            "type": "connection_status_change",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "connection_id": connection_id,
                "source_device_id": source_device_id,
                "target_device_id": target_device_id,
                "old_status": old_status,
                "new_status": new_status
            }
        }
        await self.manager.broadcast(message)
        logger.info(f"Broadcasted connection status change: {connection_id} {old_status} -> {new_status}")
    
    async def notify_topology_refresh(self, devices_count: int, connections_count: int):
        """Notify clients that topology has been refreshed"""
        message = {
            "type": "topology_refresh",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "devices_count": devices_count,
                "connections_count": connections_count
            }
        }
        await self.manager.broadcast(message)
        logger.info(f"Broadcasted topology refresh: {devices_count} devices, {connections_count} connections")
    
    async def notify_alert(
        self,
        alert_id: str,
        severity: str,
        title: str,
        message: str,
        device_id: Optional[str] = None
    ):
        """Notify clients about an alert"""
        notification = {
            "type": "alert",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "alert_id": alert_id,
                "severity": severity,
                "title": title,
                "message": message,
                "device_id": device_id
            }
        }
        await self.manager.broadcast(notification)
        logger.info(f"Broadcasted alert: [{severity}] {title}")
    
    async def notify_metrics_update(
        self,
        device_id: str,
        metrics: Dict[str, Any]
    ):
        """Notify clients about updated metrics"""
        message = {
            "type": "metrics_update",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "device_id": device_id,
                "metrics": metrics
            }
        }
        await self.manager.broadcast(message)
        logger.debug(f"Broadcasted metrics update for device {device_id}")
    
    async def notify_discovery_progress(
        self,
        job_id: str,
        progress: int,
        status: str,
        discovered_count: int
    ):
        """Notify clients about discovery progress"""
        message = {
            "type": "discovery_progress",
            "timestamp": datetime.utcnow().isoformat(),
            "data": {
                "job_id": job_id,
                "progress": progress,
                "status": status,
                "discovered_count": discovered_count
            }
        }
        await self.manager.broadcast(message)
        logger.debug(f"Broadcasted discovery progress: {progress}%")
