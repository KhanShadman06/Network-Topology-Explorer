"""
Celery tasks for network discovery and monitoring
"""
import logging
from typing import List, Dict
from uuid import UUID

from app.celery.celery_app import celery_app
from app.db.session import SessionLocal
from app.db import base  # Import base to ensure all models are loaded
from app.db.models.device import Device
from app.db.models.connection import Connection
from datetime import datetime

logger = logging.getLogger(__name__)


@celery_app.task(name="app.celery.tasks.discover_device")
def discover_device(device_id: str):
    """
    Discover a single device using SNMP and SSH
    """
    db = SessionLocal()
    try:
        device = db.query(Device).filter(Device.id == UUID(device_id)).first()
        if not device:
            logger.error(f"Device {device_id} not found")
            return {"status": "error", "message": "Device not found"}
        
        logger.info(f"Discovering device: {device.hostname} ({device.ip_address})")
        
        # TODO: Implement actual discovery logic
        # This would use netmiko/napalm/pysnmp to:
        # 1. Connect to device
        # 2. Get interface information
        # 3. Get neighbor information (LLDP/CDP)
        # 4. Update database
        
        device.last_discovered = datetime.utcnow()
        device.last_seen = datetime.utcnow()
        device.status = "online"
        db.commit()
        
        return {"status": "success", "device_id": device_id}
    
    except Exception as e:
        logger.error(f"Error discovering device {device_id}: {str(e)}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(name="app.celery.tasks.poll_devices")
def poll_devices():
    """
    Poll all devices to check status and update metrics
    """
    db = SessionLocal()
    try:
        devices = db.query(Device).filter(Device.status != "disabled").all()
        logger.info(f"Polling {len(devices)} devices")
        
        for device in devices:
            try:
                # TODO: Implement actual polling logic
                # This would:
                # 1. Ping device
                # 2. SNMP GET for sysUptime, CPU, memory
                # 3. Update device status
                # 4. Store metrics
                
                pass  # Placeholder
            
            except Exception as e:
                logger.error(f"Error polling device {device.hostname}: {str(e)}")
                device.status = "unreachable"
        
        db.commit()
        return {"status": "success", "devices_polled": len(devices)}
    
    except Exception as e:
        logger.error(f"Error in poll_devices task: {str(e)}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(name="app.celery.tasks.refresh_topology")
def refresh_topology():
    """
    Refresh entire network topology
    """
    db = SessionLocal()
    try:
        logger.info("Starting topology refresh")
        
        devices = db.query(Device).filter(Device.status == "online").all()
        
        # TODO: Implement topology discovery
        # This would:
        # 1. Query each device for neighbor information
        # 2. Build connection map
        # 3. Deduplicate connections
        # 4. Update database
        # 5. Create topology snapshot
        
        logger.info(f"Topology refresh completed for {len(devices)} devices")
        return {"status": "success", "devices": len(devices)}
    
    except Exception as e:
        logger.error(f"Error in refresh_topology task: {str(e)}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(name="app.celery.tasks.collect_metrics")
def collect_metrics():
    """
    Collect performance metrics from all devices using SNMP and SSH
    
    Collects:
    - CPU utilization
    - Memory utilization
    - Interface bandwidth (In/Out)
    - Interface packet counts
    - Interface errors
    - System uptime
    """
    db = SessionLocal()
    try:
        logger.info("Starting metrics collection")
        
        devices = db.query(Device).filter(Device.status == "online").all()
        
        from app.db.models.metric import DeviceMetric
        from app.services.device_connection_service import DeviceConnectionService
        
        service = DeviceConnectionService(db)
        metrics_collected = 0
        
        for device in devices:
            try:
                logger.debug(f"Collecting metrics for {device.hostname} ({device.ip_address})")
                
                # Try SNMP first (faster)
                snmp_result = service.monitor_snmp(device.id)
                
                if snmp_result.get("success"):
                    snmp_data = snmp_result.get("snmp_data", {})
                    
                    # Store uptime metric
                    if "sysUpTime" in snmp_data:
                        try:
                            uptime_value = float(snmp_data["sysUpTime"])
                            uptime_metric = DeviceMetric(
                                device_id=device.id,
                                metric_type="uptime",
                                value=uptime_value,
                                unit="timeticks",
                                time=datetime.utcnow()
                            )
                            db.add(uptime_metric)
                            metrics_collected += 1
                        except (ValueError, TypeError) as e:
                            logger.debug(f"Could not parse uptime for {device.hostname}: {e}")
                    
                    # Store interface count
                    if "ifNumber" in snmp_data:
                        try:
                            iface_count = float(snmp_data["ifNumber"])
                            iface_metric = DeviceMetric(
                                device_id=device.id,
                                metric_type="interface_count",
                                value=iface_count,
                                unit="count",
                                time=datetime.utcnow()
                            )
                            db.add(iface_metric)
                            metrics_collected += 1
                        except (ValueError, TypeError) as e:
                            logger.debug(f"Could not parse interface count for {device.hostname}: {e}")
                
                # Get interface statistics
                iface_result = service.get_interface_stats(device.id)
                
                if iface_result.get("success") and "parsed_interfaces" in iface_result:
                    interfaces = iface_result.get("parsed_interfaces", [])
                    
                    for iface in interfaces:
                        iface_name = iface.get("name", "unknown")
                        timestamp = datetime.utcnow()
                        
                        # Bandwidth In
                        if "bandwidth_in" in iface:
                            bw_in = DeviceMetric(
                                device_id=device.id,
                                metric_type=f"bandwidth_in",
                                value=float(iface["bandwidth_in"]),
                                unit="mbps",
                                time=timestamp
                            )
                            db.add(bw_in)
                            metrics_collected += 1
                        
                        # Bandwidth Out
                        if "bandwidth_out" in iface:
                            bw_out = DeviceMetric(
                                device_id=device.id,
                                metric_type=f"bandwidth_out",
                                value=float(iface["bandwidth_out"]),
                                unit="mbps",
                                time=timestamp
                            )
                            db.add(bw_out)
                            metrics_collected += 1
                        
                        # Packets In
                        if "packets_in" in iface:
                            pkt_in = DeviceMetric(
                                device_id=device.id,
                                metric_type=f"packets_in",
                                value=float(iface["packets_in"]),
                                unit="packets",
                                time=timestamp
                            )
                            db.add(pkt_in)
                            metrics_collected += 1
                        
                        # Packets Out
                        if "packets_out" in iface:
                            pkt_out = DeviceMetric(
                                device_id=device.id,
                                metric_type=f"packets_out",
                                value=float(iface["packets_out"]),
                                unit="packets",
                                time=timestamp
                            )
                            db.add(pkt_out)
                            metrics_collected += 1
                        
                        # Errors
                        if "errors" in iface:
                            errors = DeviceMetric(
                                device_id=device.id,
                                metric_type=f"errors",
                                value=float(iface["errors"]),
                                unit="count",
                                time=timestamp
                            )
                            db.add(errors)
                            metrics_collected += 1
                
                # Update device last_seen timestamp
                device.last_seen = datetime.utcnow()
                
            except Exception as e:
                logger.error(f"Error collecting metrics for {device.hostname}: {str(e)}")
                # Mark device as unreachable if metrics collection fails
                device.status = "unreachable"
        
        db.commit()
        logger.info(f"Metrics collection completed: {metrics_collected} metrics from {len(devices)} devices")
        return {"status": "success", "devices": len(devices), "metrics_collected": metrics_collected}
    
    except Exception as e:
        logger.error(f"Error in collect_metrics task: {str(e)}")
        db.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        db.close()


@celery_app.task(name="app.celery.tasks.discover_network")
def discover_network(seed_ips: List[str], credentials_id: str):
    """
    Discover entire network starting from seed devices
    """
    db = SessionLocal()
    try:
        logger.info(f"Starting network discovery from {len(seed_ips)} seed IPs")
        
        discovered_devices = []
        to_discover = set(seed_ips)
        discovered = set()
        
        while to_discover:
            ip = to_discover.pop()
            if ip in discovered:
                continue
            
            logger.info(f"Discovering device at {ip}")
            
            # TODO: Implement actual network discovery
            # This would:
            # 1. Connect to device
            # 2. Get device information
            # 3. Create/update device in database
            # 4. Get neighbor information
            # 5. Add neighbors to to_discover queue
            # 6. Build connections
            
            discovered.add(ip)
        
        logger.info(f"Network discovery completed. Found {len(discovered)} devices")
        return {"status": "success", "devices_found": len(discovered)}
    
    except Exception as e:
        logger.error(f"Error in discover_network task: {str(e)}")
        return {"status": "error", "message": str(e)}
    finally:
        db.close()
