"""
Topology Auto-Discovery and Building Service
Discovers network topology using LLDP/CDP neighbor information
"""
import logging
from typing import List, Dict, Set, Tuple
from sqlalchemy.orm import Session
from uuid import UUID
import networkx as nx

from app.db.models.device import Device
from app.db.models.interface import Interface
from app.db.models.connection import Connection
from app.discovery.ssh_discovery import discover_device_ssh
from app.core.security import decrypt_credential

logger = logging.getLogger(__name__)


class TopologyBuilder:
    """Builds network topology from device neighbor information"""
    
    def __init__(self, db: Session):
        self.db = db
        self.graph = nx.Graph()
        self.discovered_devices: Set[str] = set()
        self.discovered_connections: Set[Tuple[str, str]] = set()
    
    def discover_topology_from_seed(
        self,
        seed_device_id: UUID,
        max_depth: int = 5,
        credential_id: UUID = None
    ) -> Dict:
        """
        Discover entire topology starting from a seed device
        Uses BFS traversal through neighbor relationships
        """
        result = {
            "devices_discovered": 0,
            "connections_discovered": 0,
            "errors": []
        }
        
        # Get seed device
        seed_device = self.db.query(Device).filter(Device.id == seed_device_id).first()
        if not seed_device:
            result["errors"].append("Seed device not found")
            return result
        
        # Get credentials
        if not credential_id and seed_device.credential_id:
            credential_id = seed_device.credential_id
        
        if not credential_id:
            result["errors"].append("No credentials available for discovery")
            return result
        
        from app.db.models.credential import Credential
        credential = self.db.query(Credential).filter(Credential.id == credential_id).first()
        if not credential:
            result["errors"].append("Credential not found")
            return result
        
        # Decrypt credentials
        username = credential.username
        password = decrypt_credential(credential.password) if credential.password else None
        enable_password = decrypt_credential(credential.enable_password) if credential.enable_password else None
        
        # BFS queue: (device_id, depth)
        queue = [(seed_device_id, 0)]
        visited = set()
        
        while queue:
            current_device_id, depth = queue.pop(0)
            
            if depth > max_depth:
                continue
            
            if current_device_id in visited:
                continue
            
            visited.add(current_device_id)
            
            # Get device from database
            device = self.db.query(Device).filter(Device.id == current_device_id).first()
            if not device:
                continue
            
            logger.info(f"Discovering neighbors for {device.hostname} (depth {depth})")
            
            # Discover device via SSH
            try:
                discovery_result = discover_device_ssh(
                    device.ip_address,
                    username,
                    password,
                    enable_password
                )
                
                if not discovery_result["success"]:
                    result["errors"].append(f"Failed to discover {device.hostname}: {discovery_result['error']}")
                    continue
                
                # Update device information
                device_info = discovery_result["device_info"]
                if device_info.get("hostname"):
                    device.hostname = device_info["hostname"]
                if device_info.get("vendor"):
                    device.vendor = device_info["vendor"]
                if device_info.get("model"):
                    device.model = device_info["model"]
                if device_info.get("device_type"):
                    device.device_type = device_info["device_type"]
                
                device.status = "online"
                device.last_discovered = self.db.query(Device).filter(Device.id == device.id).first().last_discovered
                
                # Process interfaces
                for iface_data in discovery_result["interfaces"]:
                    interface = self.db.query(Interface).filter(
                        Interface.device_id == device.id,
                        Interface.name == iface_data["name"]
                    ).first()
                    
                    if not interface:
                        interface = Interface(
                            device_id=device.id,
                            name=iface_data["name"],
                            interface_type="ethernet",
                            status=iface_data.get("status", "unknown").lower(),
                            ip_address=iface_data.get("ip_address")
                        )
                        self.db.add(interface)
                    else:
                        interface.status = iface_data.get("status", "unknown").lower()
                        interface.ip_address = iface_data.get("ip_address")
                
                self.db.flush()
                
                # Process neighbors
                for neighbor in discovery_result["neighbors"]:
                    neighbor_ip = neighbor.get("neighbor_ip")
                    neighbor_id = neighbor.get("neighbor_id")
                    
                    if not neighbor_ip:
                        continue
                    
                    # Find or create neighbor device
                    neighbor_device = self.db.query(Device).filter(
                        Device.ip_address == neighbor_ip
                    ).first()
                    
                    if not neighbor_device:
                        # Create placeholder device
                        neighbor_device = Device(
                            hostname=neighbor_id or neighbor_ip,
                            ip_address=neighbor_ip,
                            device_type="unknown",
                            status="discovered",
                            credential_id=credential_id
                        )
                        self.db.add(neighbor_device)
                        self.db.flush()
                        
                        result["devices_discovered"] += 1
                        
                        # Add to queue for discovery
                        if depth < max_depth:
                            queue.append((neighbor_device.id, depth + 1))
                    
                    # Create connection if not exists
                    connection = self._create_connection(
                        device.id,
                        neighbor_device.id,
                        neighbor.get("local_interface"),
                        neighbor.get("remote_interface"),
                        neighbor.get("protocol", "lldp")
                    )
                    
                    if connection:
                        result["connections_discovered"] += 1
                
                self.db.commit()
                
            except Exception as e:
                logger.error(f"Error discovering {device.hostname}: {str(e)}")
                result["errors"].append(f"Error discovering {device.hostname}: {str(e)}")
                self.db.rollback()
        
        return result
    
    def _create_connection(
        self,
        source_device_id: UUID,
        target_device_id: UUID,
        local_interface_name: str,
        remote_interface_name: str,
        protocol: str
    ) -> Connection:
        """Create a connection between two devices if it doesn't exist"""
        
        # Check if connection already exists (bidirectional)
        existing = self.db.query(Connection).filter(
            (
                (Connection.source_device_id == source_device_id) &
                (Connection.target_device_id == target_device_id)
            ) |
            (
                (Connection.source_device_id == target_device_id) &
                (Connection.target_device_id == source_device_id)
            )
        ).first()
        
        if existing:
            return None
        
        # Find interfaces
        source_interface = None
        target_interface = None
        
        if local_interface_name:
            source_interface = self.db.query(Interface).filter(
                Interface.device_id == source_device_id,
                Interface.name == local_interface_name
            ).first()
        
        if remote_interface_name:
            target_interface = self.db.query(Interface).filter(
                Interface.device_id == target_device_id,
                Interface.name == remote_interface_name
            ).first()
        
        # Create connection
        connection = Connection(
            source_device_id=source_device_id,
            target_device_id=target_device_id,
            source_interface_id=source_interface.id if source_interface else None,
            target_interface_id=target_interface.id if target_interface else None,
            link_type="physical",
            status="active",
            discovery_protocol=protocol
        )
        
        self.db.add(connection)
        
        logger.info(f"Created connection from {source_device_id} to {target_device_id}")
        
        return connection
    
    def rebuild_topology_graph(self) -> nx.Graph:
        """
        Rebuild the topology graph from database connections
        Returns a NetworkX graph for analysis
        """
        graph = nx.Graph()
        
        # Add all devices as nodes
        devices = self.db.query(Device).all()
        for device in devices:
            graph.add_node(
                str(device.id),
                hostname=device.hostname,
                ip_address=device.ip_address,
                device_type=device.device_type,
                vendor=device.vendor,
                status=device.status
            )
        
        # Add all connections as edges
        connections = self.db.query(Connection).all()
        for conn in connections:
            graph.add_edge(
                str(conn.source_device_id),
                str(conn.target_device_id),
                connection_id=str(conn.id),
                link_type=conn.link_type,
                status=conn.status,
                bandwidth=conn.bandwidth
            )
        
        logger.info(f"Built topology graph with {graph.number_of_nodes()} nodes and {graph.number_of_edges()} edges")
        
        return graph
    
    def find_shortest_path(
        self,
        source_device_id: UUID,
        target_device_id: UUID
    ) -> List[UUID]:
        """Find shortest path between two devices"""
        graph = self.rebuild_topology_graph()
        
        try:
            path = nx.shortest_path(
                graph,
                str(source_device_id),
                str(target_device_id)
            )
            return [UUID(node_id) for node_id in path]
        except nx.NetworkXNoPath:
            logger.warning(f"No path found between {source_device_id} and {target_device_id}")
            return []
        except Exception as e:
            logger.error(f"Error finding path: {str(e)}")
            return []
    
    def detect_loops(self) -> List[List[UUID]]:
        """Detect loops in the topology"""
        graph = self.rebuild_topology_graph()
        
        cycles = nx.cycle_basis(graph)
        
        return [
            [UUID(node_id) for node_id in cycle]
            for cycle in cycles
        ]
    
    def get_topology_layers(self) -> Dict[str, List[Device]]:
        """
        Organize devices into layers (core, distribution, access)
        Based on connection patterns and device types
        """
        graph = self.rebuild_topology_graph()
        
        layers = {
            "core": [],
            "distribution": [],
            "access": []
        }
        
        # Calculate degree (number of connections) for each device
        degrees = dict(graph.degree())
        
        devices = self.db.query(Device).all()
        
        for device in devices:
            device_id = str(device.id)
            degree = degrees.get(device_id, 0)
            
            # Simple heuristic: high degree = core, medium = distribution, low = access
            if degree >= 5 or device.device_type == "router":
                layers["core"].append(device)
            elif degree >= 2 or device.device_type == "switch":
                layers["distribution"].append(device)
            else:
                layers["access"].append(device)
        
        return layers
    
    def get_redundancy_analysis(self) -> Dict:
        """Analyze network redundancy and single points of failure"""
        graph = self.rebuild_topology_graph()
        
        # Find articulation points (devices whose removal disconnects the network)
        articulation_points = list(nx.articulation_points(graph))
        
        # Find bridges (connections whose removal disconnects the network)
        bridges = list(nx.bridges(graph))
        
        result = {
            "single_points_of_failure": [
                UUID(node_id) for node_id in articulation_points
            ],
            "critical_connections": [
                (UUID(edge[0]), UUID(edge[1])) for edge in bridges
            ],
            "is_connected": nx.is_connected(graph),
            "number_of_components": nx.number_connected_components(graph)
        }
        
        return result
