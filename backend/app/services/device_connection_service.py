"""
Device Connection Service
Handles SSH, SNMP, and API connections to network devices
"""
import logging
from typing import Dict, List, Optional, Any
from uuid import UUID
from sqlalchemy.orm import Session
from datetime import datetime

from app.db.models.device import Device
from app.db.models.credential import Credential
from app.core.config import settings

logger = logging.getLogger(__name__)


class DeviceConnectionService:
    """Service for managing device connections"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def test_connectivity(self, device_id: UUID) -> Dict[str, Any]:
        """Test if device is reachable"""
        import socket
        
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return {"success": False, "error": "Device not found"}
        
        try:
            # Test TCP connectivity on common ports (SSH, SNMP, HTTP)
            ports_to_test = [22, 161, 80, 443]
            connection_settings = self._get_connection_settings(device)
            custom_ports = [
                self._parse_port(connection_settings.get("ssh_port")),
                self._parse_port(connection_settings.get("snmp_port")),
                self._parse_port(connection_settings.get("api_port"))
            ]
            for port in custom_ports:
                if port and port not in ports_to_test:
                    ports_to_test.append(port)
            for port in self._get_service_ports(device):
                if port not in ports_to_test:
                    ports_to_test.append(port)

            reachable = False
            open_ports = []
            
            for port in ports_to_test:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(2)
                    result = sock.connect_ex((str(device.ip_address), port))
                    sock.close()
                    
                    if result == 0:
                        reachable = True
                        open_ports.append(port)
                except:
                    pass
            
            return {
                "success": True,
                "reachable": reachable,
                "ip_address": str(device.ip_address),
                "hostname": device.hostname,
                "open_ports": open_ports,
                "message": f"Device is {'reachable' if reachable else 'not reachable'}"
            }
        except Exception as e:
            logger.error(f"Connectivity test failed for {device.hostname}: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def connect_ssh(self, device_id: UUID) -> Dict[str, Any]:
        """Establish SSH connection to device"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return {"success": False, "error": "Device not found"}
        
        if not device.credentials:
            return {"success": False, "error": "No credentials configured"}
        
        try:
            from netmiko import ConnectHandler
            
            # Decrypt credentials (placeholder - implement encryption)
            credentials = device.credentials
            
            # Determine device type
            device_type = self._map_vendor_to_netmiko(device.vendor, device.device_type)
            ssh_port = self._get_connection_port(device, "ssh_port", settings.DEFAULT_SSH_PORT)
            
            # Connection parameters
            connection_params = {
                'device_type': device_type,
                'host': str(device.ip_address),
                'username': credentials.username,
                'password': credentials.password_encrypted.decode() if credentials.password_encrypted else '',
                'port': ssh_port,
                'timeout': settings.SSH_TIMEOUT,
                'session_log': f'/tmp/netmiko_{device.hostname}.log'
            }
            
            # Connect
            connection = ConnectHandler(**connection_params)
            
            # Update device status
            device.status = "online"
            device.last_seen = datetime.utcnow()
            self.db.commit()
            
            return {
                "success": True,
                "connection": connection,
                "device_type": device_type,
                "hostname": device.hostname
            }
            
        except Exception as e:
            logger.error(f"SSH connection failed for {device.hostname}: {str(e)}")
            device.status = "unreachable"
            self.db.commit()
            return {"success": False, "error": str(e)}
    
    def execute_commands(self, device_id: UUID, commands: List[str]) -> Dict[str, Any]:
        """Execute commands on device via SSH"""
        connection_result = self.connect_ssh(device_id)
        
        if not connection_result.get("success"):
            return connection_result
        
        try:
            connection = connection_result["connection"]
            results = {}
            
            for command in commands:
                output = connection.send_command(command)
                results[command] = output
            
            # Close connection
            connection.disconnect()
            
            return {
                "success": True,
                "device_id": str(device_id),
                "commands": commands,
                "results": results,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Command execution failed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def get_device_info(self, device_id: UUID) -> Dict[str, Any]:
        """Get comprehensive device information via SSH"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return {"success": False, "error": "Device not found"}
        
        # Determine commands based on vendor
        commands = self._get_info_commands(device.vendor, device.device_type)
        
        return self.execute_commands(device_id, commands)
    
    def get_interface_stats(self, device_id: UUID, interface_name: Optional[str] = None) -> Dict[str, Any]:
        """Get interface statistics"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return {"success": False, "error": "Device not found"}
        
        commands = self._get_interface_commands(device.vendor, interface_name)
        result = self.execute_commands(device_id, commands)
        
        if result.get("success"):
            # Parse interface statistics
            parsed_data = self._parse_interface_data(
                result["results"],
                device.vendor
            )
            result["parsed_interfaces"] = parsed_data
        
        return result
    
    def monitor_snmp(self, device_id: UUID) -> Dict[str, Any]:
        """Monitor device via SNMP"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return {"success": False, "error": "Device not found"}
        
        if not device.credentials or not device.credentials.snmp_community_encrypted:
            return {"success": False, "error": "No SNMP credentials configured"}
        
        try:
            from pysnmp.hlapi import (
                SnmpEngine, CommunityData, UdpTransportTarget,
                ContextData, ObjectType, ObjectIdentity, getCmd
            )
            
            community = device.credentials.snmp_community_encrypted.decode()
            snmp_port = self._get_connection_port(device, "snmp_port", settings.DEFAULT_SNMP_PORT)
            
            # OIDs to query
            oids = {
                'sysDescr': '1.3.6.1.2.1.1.1.0',
                'sysUpTime': '1.3.6.1.2.1.1.3.0',
                'sysName': '1.3.6.1.2.1.1.5.0',
                'ifNumber': '1.3.6.1.2.1.2.1.0'
            }
            
            results = {}
            
            for name, oid in oids.items():
                iterator = getCmd(
                    SnmpEngine(),
                    CommunityData(community, mpModel=1),  # SNMPv2c
                    UdpTransportTarget((str(device.ip_address), snmp_port), timeout=5),
                    ContextData(),
                    ObjectType(ObjectIdentity(oid))
                )
                
                errorIndication, errorStatus, errorIndex, varBinds = next(iterator)
                
                if errorIndication:
                    logger.error(f"SNMP error: {errorIndication}")
                    continue
                
                for varBind in varBinds:
                    results[name] = str(varBind[1])
            
            return {
                "success": True,
                "device_id": str(device_id),
                "snmp_data": results,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"SNMP monitoring failed: {str(e)}")
            return {"success": False, "error": str(e)}
    
    def get_running_config(self, device_id: UUID) -> Dict[str, Any]:
        """Retrieve running configuration"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return {"success": False, "error": "Device not found"}
        
        command = self._get_config_command(device.vendor)
        return self.execute_commands(device_id, [command])
    
    # Helper methods

    def _get_connection_settings(self, device: Device) -> Dict[str, Any]:
        """Return per-device connection settings stored in custom_attributes"""
        attributes = device.custom_attributes or {}
        if isinstance(attributes, dict):
            settings = attributes.get("connection_settings")
            if isinstance(settings, dict):
                return settings
        return {}

    def _get_connection_port(self, device: Device, key: str, default: int) -> int:
        """Return a validated port number for a given key or default"""
        connection_settings = self._get_connection_settings(device)
        port = self._parse_port(connection_settings.get(key))
        return port if port else default

    def _parse_port(self, value: Any) -> Optional[int]:
        """Convert a value to a valid TCP/UDP port if possible"""
        try:
            port = int(value)
            if 1 <= port <= 65535:
                return port
        except (TypeError, ValueError):
            pass
        return None

    def _get_service_ports(self, device: Device) -> List[int]:
        """Extract custom service ports from device attributes"""
        attributes = device.custom_attributes or {}
        ports: List[int] = []
        if isinstance(attributes, dict):
            service_endpoints = attributes.get("service_endpoints")
            if isinstance(service_endpoints, list):
                for endpoint in service_endpoints:
                    if isinstance(endpoint, dict):
                        port = self._parse_port(endpoint.get("port"))
                        if port:
                            ports.append(port)
        return ports
    
    def _map_vendor_to_netmiko(self, vendor: str, device_type: str) -> str:
        """Map vendor to Netmiko device type"""
        vendor_lower = vendor.lower() if vendor else ""
        
        mapping = {
            "cisco": "cisco_ios",
            "juniper": "juniper_junos",
            "arista": "arista_eos",
            "hp": "hp_comware",
            "huawei": "huawei",
            "mikrotik": "mikrotik_routeros",
            "fortinet": "fortinet",
            "palo alto": "paloalto_panos",
            "dell": "dell_os10"
        }
        
        for key, value in mapping.items():
            if key in vendor_lower:
                return value
        
        return "cisco_ios"  # Default fallback
    
    def _get_info_commands(self, vendor: str, device_type: str) -> List[str]:
        """Get device info commands based on vendor"""
        vendor_lower = vendor.lower() if vendor else ""
        
        if "cisco" in vendor_lower:
            return [
                "show version",
                "show ip interface brief",
                "show inventory",
                "show processes cpu",
                "show memory statistics"
            ]
        elif "juniper" in vendor_lower:
            return [
                "show version",
                "show interfaces terse",
                "show chassis hardware",
                "show system processes extensive"
            ]
        elif "arista" in vendor_lower:
            return [
                "show version",
                "show interfaces status",
                "show system environment all"
            ]
        else:
            return ["show version"]
    
    def _get_interface_commands(self, vendor: str, interface_name: Optional[str]) -> List[str]:
        """Get interface commands based on vendor"""
        vendor_lower = vendor.lower() if vendor else ""
        
        if "cisco" in vendor_lower:
            if interface_name:
                return [
                    f"show interface {interface_name}",
                    f"show interface {interface_name} stats"
                ]
            return ["show ip interface brief", "show interfaces"]
        
        elif "juniper" in vendor_lower:
            if interface_name:
                return [f"show interfaces {interface_name} extensive"]
            return ["show interfaces terse", "show interfaces"]
        
        return ["show interfaces"]
    
    def _get_config_command(self, vendor: str) -> str:
        """Get configuration command based on vendor"""
        vendor_lower = vendor.lower() if vendor else ""
        
        if "cisco" in vendor_lower:
            return "show running-config"
        elif "juniper" in vendor_lower:
            return "show configuration"
        elif "arista" in vendor_lower:
            return "show running-config"
        else:
            return "show running-config"
    
    def _parse_ping_time(self, ping_output: str) -> Optional[float]:
        """Parse average ping time from ping output"""
        try:
            # Extract avg time from ping output
            import re
            match = re.search(r'avg = ([\d.]+)', ping_output)
            if match:
                return float(match.group(1))
        except:
            pass
        return None
    
    def _parse_interface_data(self, command_outputs: Dict[str, str], vendor: str) -> List[Dict]:
        """Parse interface data from command outputs"""
        # This is a simplified parser - implement vendor-specific parsing
        interfaces = []
        
        # TODO: Implement proper TextFSM or NTC-Templates parsing
        # For now, return raw data
        
        return interfaces
    
    def disconnect_all(self):
        """Close all active connections"""
        # Implement connection pooling cleanup
        pass
