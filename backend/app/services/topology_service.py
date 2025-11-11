from sqlalchemy.orm import Session
from typing import Dict, List, Optional, Any
from uuid import UUID
import networkx as nx

from app.db.models.device import Device
from app.db.models.connection import Connection


class TopologyService:
    """Service for topology operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_topology(self, include_offline: bool = False) -> Dict[str, Any]:
        """Get network topology"""
        query = self.db.query(Device)
        
        if not include_offline:
            query = query.filter(Device.status == "online")
        
        devices = query.all()
        
        # Get all connections by default, can be filtered later if needed
        connections = self.db.query(Connection).all()
        
        return {
            "devices": [self._device_to_dict(d) for d in devices],
            "connections": [self._connection_to_dict(c) for c in connections],
            "metadata": {
                "total_devices": len(devices),
                "total_connections": len(connections),
                "timestamp": str(datetime.utcnow())
            }
        }
    
    def get_full_topology(self) -> Dict[str, Any]:
        """Get complete network graph"""
        devices = self.db.query(Device).all()
        connections = self.db.query(Connection).all()
        
        # Build graph using NetworkX for analysis
        G = self._build_graph(devices, connections)
        
        return {
            "nodes": [self._device_to_node(d) for d in devices],
            "edges": [self._connection_to_edge(c) for c in connections],
            "statistics": {
                "total_nodes": G.number_of_nodes(),
                "total_edges": G.number_of_edges(),
                "connected_components": nx.number_connected_components(G.to_undirected()),
                "average_degree": sum(dict(G.degree()).values()) / G.number_of_nodes() if G.number_of_nodes() > 0 else 0
            }
        }
    
    def get_device_centric_topology(self, device_id: UUID, depth: int = 1) -> Optional[Dict]:
        """Get topology centered on a specific device"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return None
        
        # BFS to find devices within depth
        visited = set()
        current_level = {device_id}
        all_devices = {device_id: device}
        all_connections = []
        
        for _ in range(depth):
            next_level = set()
            
            # Find connections for current level
            connections = self.db.query(Connection).filter(
                or_(
                    Connection.source_device_id.in_(current_level),
                    Connection.target_device_id.in_(current_level)
                )
            ).all()
            
            for conn in connections:
                all_connections.append(conn)
                
                # Add neighboring devices
                if conn.source_device_id in current_level:
                    next_device_id = conn.target_device_id
                else:
                    next_device_id = conn.source_device_id
                
                if next_device_id not in visited:
                    next_level.add(next_device_id)
                    device_obj = self.db.query(Device).filter(Device.id == next_device_id).first()
                    if device_obj:
                        all_devices[next_device_id] = device_obj
            
            visited.update(current_level)
            current_level = next_level
        
        return {
            "center_device": self._device_to_dict(device),
            "devices": [self._device_to_dict(d) for d in all_devices.values()],
            "connections": [self._connection_to_dict(c) for c in all_connections],
            "depth": depth
        }
    
    def find_shortest_path(self, source_id: UUID, target_id: UUID) -> Optional[List]:
        """Find shortest path between two devices"""
        devices = self.db.query(Device).all()
        connections = self.db.query(Connection).all()
        
        G = self._build_graph(devices, connections)
        
        try:
            path = nx.shortest_path(G, source=str(source_id), target=str(target_id))
            
            # Get device details for path
            path_devices = []
            for device_id_str in path:
                device = self.db.query(Device).filter(Device.id == UUID(device_id_str)).first()
                if device:
                    path_devices.append(self._device_to_dict(device))
            
            return path_devices
        except nx.NetworkXNoPath:
            return None
    
    def get_topology_layers(self) -> Dict[str, List]:
        """Get topology organized by network layers"""
        devices = self.db.query(Device).all()
        
        layers = {
            "core": [],
            "distribution": [],
            "access": [],
            "unknown": []
        }
        
        # Simple heuristic based on device type
        for device in devices:
            if device.device_type in ["router", "core-router"]:
                layers["core"].append(self._device_to_dict(device))
            elif device.device_type in ["distribution-switch", "l3-switch"]:
                layers["distribution"].append(self._device_to_dict(device))
            elif device.device_type in ["switch", "access-switch"]:
                layers["access"].append(self._device_to_dict(device))
            else:
                layers["unknown"].append(self._device_to_dict(device))
        
        return layers
    
    def get_topology_statistics(self) -> Dict[str, Any]:
        """Get topology statistics"""
        from sqlalchemy import func
        
        total_devices = self.db.query(func.count(Device.id)).scalar()
        online_devices = self.db.query(func.count(Device.id)).filter(Device.status == "online").scalar()
        total_connections = self.db.query(func.count(Connection.id)).scalar()
        
        # Device type distribution
        device_types = self.db.query(
            Device.device_type,
            func.count(Device.id)
        ).group_by(Device.device_type).all()
        
        # Vendor distribution
        vendors = self.db.query(
            Device.vendor,
            func.count(Device.id)
        ).group_by(Device.vendor).all()
        
        return {
            "total_devices": total_devices,
            "online_devices": online_devices,
            "offline_devices": total_devices - online_devices,
            "total_connections": total_connections,
            "device_types": {dt: count for dt, count in device_types if dt},
            "vendors": {v: count for v, count in vendors if v}
        }
    
    def trigger_topology_refresh(self) -> str:
        """Trigger full topology refresh"""
        from app.celery.tasks import refresh_topology
        
        result = refresh_topology.delay()
        return result.id
    
    def _build_graph(self, devices: List[Device], connections: List[Connection]) -> nx.DiGraph:
        """Build NetworkX graph from devices and connections"""
        G = nx.DiGraph()
        
        for device in devices:
            G.add_node(str(device.id), **self._device_to_dict(device))
        
        for conn in connections:
            G.add_edge(
                str(conn.source_device_id),
                str(conn.target_device_id),
                **self._connection_to_dict(conn)
            )
        
        return G
    
    def _device_to_dict(self, device: Device) -> Dict:
        """Convert device to dictionary"""
        return {
            "id": str(device.id),
            "hostname": device.hostname,
            "ip_address": str(device.ip_address),
            "device_type": device.device_type,
            "vendor": device.vendor,
            "model": device.model,
            "status": device.status,
            "location": device.location
        }
    
    def _device_to_node(self, device: Device) -> Dict:
        """Convert device to node format for visualization"""
        return {
            "id": str(device.id),
            "data": {
                "label": device.hostname,
                "ip": str(device.ip_address),
                "type": device.device_type,
                "status": device.status,
                "vendor": device.vendor
            },
            "position": {"x": 0, "y": 0}  # Position will be calculated by frontend
        }
    
    def _connection_to_dict(self, connection: Connection) -> Dict:
        """Convert connection to dictionary"""
        return {
            "id": str(connection.id),
            "source_device_id": str(connection.source_device_id),
            "target_device_id": str(connection.target_device_id),
            "link_type": connection.link_type,
            "status": connection.status
        }
    
    def _connection_to_edge(self, connection: Connection) -> Dict:
        """Convert connection to edge format for visualization"""
        return {
            "id": str(connection.id),
            "source": str(connection.source_device_id),
            "target": str(connection.target_device_id),
            "type": "default",
            "data": {
                "link_type": connection.link_type,
                "status": connection.status,
                "bandwidth": connection.bandwidth
            }
        }


from datetime import datetime
from sqlalchemy import or_
