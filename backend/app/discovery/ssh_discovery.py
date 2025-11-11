"""
SSH-based device discovery using Netmiko
"""
import logging
from typing import Dict, Any, Optional
from netmiko import ConnectHandler
from netmiko.exceptions import NetmikoTimeoutException, NetmikoAuthenticationException
import re

logger = logging.getLogger(__name__)


class SSHDiscovery:
    """SSH-based device discovery and interrogation"""
    
    def __init__(self, hostname: str, username: str, password: str, enable_password: Optional[str] = None):
        self.hostname = hostname
        self.username = username
        self.password = password
        self.enable_password = enable_password
        self.connection = None
        
    def connect(self, device_type: str = "autodetect") -> bool:
        """
        Connect to device via SSH
        Returns True if successful, False otherwise
        """
        try:
            device = {
                "device_type": device_type,
                "host": self.hostname,
                "username": self.username,
                "password": self.password,
                "timeout": 30,
                "session_timeout": 60,
            }
            
            if self.enable_password:
                device["secret"] = self.enable_password
            
            self.connection = ConnectHandler(**device)
            
            # Enter enable mode if needed
            if self.enable_password:
                self.connection.enable()
            
            logger.info(f"Successfully connected to {self.hostname} via SSH")
            return True
            
        except NetmikoAuthenticationException as e:
            logger.error(f"Authentication failed for {self.hostname}: {str(e)}")
            return False
        except NetmikoTimeoutException as e:
            logger.error(f"Connection timeout for {self.hostname}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Error connecting to {self.hostname}: {str(e)}")
            return False
    
    def disconnect(self):
        """Disconnect from device"""
        if self.connection:
            try:
                self.connection.disconnect()
                logger.info(f"Disconnected from {self.hostname}")
            except Exception as e:
                logger.error(f"Error disconnecting from {self.hostname}: {str(e)}")
    
    def get_device_info(self) -> Dict[str, Any]:
        """
        Get basic device information
        Works for Cisco, Juniper, and other vendors
        """
        if not self.connection:
            return {}
        
        info = {
            "hostname": None,
            "vendor": None,
            "model": None,
            "version": None,
            "serial_number": None,
            "device_type": None
        }
        
        try:
            # Detect device type based on prompt
            device_type = self.connection.device_type
            
            if "cisco" in device_type.lower():
                info.update(self._get_cisco_info())
            elif "juniper" in device_type.lower():
                info.update(self._get_juniper_info())
            else:
                # Generic approach
                info.update(self._get_generic_info())
            
        except Exception as e:
            logger.error(f"Error getting device info from {self.hostname}: {str(e)}")
        
        return info
    
    def _get_cisco_info(self) -> Dict[str, Any]:
        """Get information from Cisco devices"""
        info = {}
        
        try:
            # Get version information
            output = self.connection.send_command("show version")
            
            # Extract hostname
            hostname_match = re.search(r'(\S+)\s+uptime', output)
            if hostname_match:
                info["hostname"] = hostname_match.group(1)
            
            # Extract model
            model_match = re.search(r'[Cc]isco\s+(\S+)', output)
            if model_match:
                info["model"] = model_match.group(1)
            
            # Extract version
            version_match = re.search(r'Version\s+([^\s,]+)', output)
            if version_match:
                info["version"] = version_match.group(1)
            
            # Extract serial
            serial_match = re.search(r'[Pp]rocessor board ID\s+(\S+)', output)
            if serial_match:
                info["serial_number"] = serial_match.group(1)
            
            info["vendor"] = "Cisco"
            
            # Determine device type
            if "switch" in output.lower():
                info["device_type"] = "switch"
            elif "router" in output.lower():
                info["device_type"] = "router"
            
        except Exception as e:
            logger.error(f"Error parsing Cisco info: {str(e)}")
        
        return info
    
    def _get_juniper_info(self) -> Dict[str, Any]:
        """Get information from Juniper devices"""
        info = {}
        
        try:
            output = self.connection.send_command("show version")
            
            # Extract hostname
            hostname_match = re.search(r'Hostname:\s+(\S+)', output)
            if hostname_match:
                info["hostname"] = hostname_match.group(1)
            
            # Extract model
            model_match = re.search(r'Model:\s+(\S+)', output)
            if model_match:
                info["model"] = model_match.group(1)
            
            # Extract version
            version_match = re.search(r'JUNOS\s+\[([^\]]+)\]', output)
            if version_match:
                info["version"] = version_match.group(1)
            
            info["vendor"] = "Juniper"
            info["device_type"] = "router"
            
        except Exception as e:
            logger.error(f"Error parsing Juniper info: {str(e)}")
        
        return info
    
    def _get_generic_info(self) -> Dict[str, Any]:
        """Get information from generic devices"""
        info = {}
        
        try:
            # Try common commands
            commands = ["show version", "display version", "get system status"]
            
            for cmd in commands:
                try:
                    output = self.connection.send_command(cmd, expect_string=r'#')
                    if output:
                        info["raw_version"] = output[:200]
                        break
                except Exception:
                    continue
            
        except Exception as e:
            logger.error(f"Error getting generic info: {str(e)}")
        
        return info
    
    def get_interfaces(self) -> list:
        """Get interface information"""
        if not self.connection:
            return []
        
        interfaces = []
        
        try:
            device_type = self.connection.device_type
            
            if "cisco" in device_type.lower():
                interfaces = self._get_cisco_interfaces()
            elif "juniper" in device_type.lower():
                interfaces = self._get_juniper_interfaces()
            
        except Exception as e:
            logger.error(f"Error getting interfaces from {self.hostname}: {str(e)}")
        
        return interfaces
    
    def _get_cisco_interfaces(self) -> list:
        """Get interfaces from Cisco device"""
        interfaces = []
        
        try:
            output = self.connection.send_command("show ip interface brief")
            
            # Parse output line by line
            for line in output.split('\n'):
                # Skip header lines
                if 'Interface' in line or not line.strip():
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    interfaces.append({
                        "name": parts[0],
                        "ip_address": parts[1] if len(parts) > 1 else None,
                        "status": parts[4] if len(parts) > 4 else "unknown",
                        "protocol": parts[5] if len(parts) > 5 else "unknown"
                    })
        
        except Exception as e:
            logger.error(f"Error parsing Cisco interfaces: {str(e)}")
        
        return interfaces
    
    def _get_juniper_interfaces(self) -> list:
        """Get interfaces from Juniper device"""
        interfaces = []
        
        try:
            output = self.connection.send_command("show interfaces terse")
            
            for line in output.split('\n'):
                if not line.strip() or 'Interface' in line:
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    interfaces.append({
                        "name": parts[0],
                        "status": parts[1] if len(parts) > 1 else "unknown",
                        "ip_address": parts[2] if len(parts) > 2 else None
                    })
        
        except Exception as e:
            logger.error(f"Error parsing Juniper interfaces: {str(e)}")
        
        return interfaces
    
    def get_neighbors(self) -> list:
        """Get neighbor information (LLDP/CDP)"""
        if not self.connection:
            return []
        
        neighbors = []
        
        try:
            device_type = self.connection.device_type
            
            if "cisco" in device_type.lower():
                # Try CDP first
                neighbors.extend(self._get_cdp_neighbors())
                # Then try LLDP
                neighbors.extend(self._get_lldp_neighbors())
            elif "juniper" in device_type.lower():
                neighbors.extend(self._get_lldp_neighbors())
            
        except Exception as e:
            logger.error(f"Error getting neighbors from {self.hostname}: {str(e)}")
        
        return neighbors
    
    def _get_cdp_neighbors(self) -> list:
        """Get CDP neighbors (Cisco)"""
        neighbors = []
        
        try:
            output = self.connection.send_command("show cdp neighbors detail")
            
            # Parse CDP output
            current_neighbor = {}
            for line in output.split('\n'):
                if 'Device ID:' in line:
                    if current_neighbor:
                        neighbors.append(current_neighbor)
                    current_neighbor = {"protocol": "cdp"}
                    current_neighbor["neighbor_id"] = line.split('Device ID:')[1].strip()
                elif 'IP address:' in line:
                    current_neighbor["neighbor_ip"] = line.split('IP address:')[1].strip()
                elif 'Platform:' in line:
                    platform = line.split('Platform:')[1].strip()
                    current_neighbor["platform"] = platform.split(',')[0].strip()
                elif 'Interface:' in line:
                    parts = line.split(',')
                    if len(parts) >= 2:
                        current_neighbor["local_interface"] = parts[0].split('Interface:')[1].strip()
                        current_neighbor["remote_interface"] = parts[1].split('Port ID')[1].strip() if 'Port ID' in parts[1] else None
            
            if current_neighbor:
                neighbors.append(current_neighbor)
        
        except Exception as e:
            logger.error(f"Error parsing CDP neighbors: {str(e)}")
        
        return neighbors
    
    def _get_lldp_neighbors(self) -> list:
        """Get LLDP neighbors"""
        neighbors = []
        
        try:
            output = self.connection.send_command("show lldp neighbors detail")
            
            # Parse LLDP output (simplified)
            current_neighbor = {}
            for line in output.split('\n'):
                if 'System Name:' in line:
                    if current_neighbor:
                        neighbors.append(current_neighbor)
                    current_neighbor = {"protocol": "lldp"}
                    current_neighbor["neighbor_id"] = line.split('System Name:')[1].strip()
                elif 'Management Address:' in line or 'IPv4 Address:' in line:
                    # Extract IP
                    ip_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', line)
                    if ip_match:
                        current_neighbor["neighbor_ip"] = ip_match.group(1)
                elif 'Local Intf:' in line or 'Local Port id:' in line:
                    current_neighbor["local_interface"] = line.split(':')[1].strip()
                elif 'Port id:' in line:
                    current_neighbor["remote_interface"] = line.split('Port id:')[1].strip()
            
            if current_neighbor:
                neighbors.append(current_neighbor)
        
        except Exception as e:
            logger.error(f"Error parsing LLDP neighbors: {str(e)}")
        
        return neighbors
    
    def get_config(self) -> str:
        """Get running configuration"""
        if not self.connection:
            return ""
        
        try:
            device_type = self.connection.device_type
            
            if "cisco" in device_type.lower():
                return self.connection.send_command("show running-config")
            elif "juniper" in device_type.lower():
                return self.connection.send_command("show configuration")
            else:
                return self.connection.send_command("show config")
        
        except Exception as e:
            logger.error(f"Error getting config from {self.hostname}: {str(e)}")
            return ""


def discover_device_ssh(
    hostname: str,
    username: str,
    password: str,
    enable_password: Optional[str] = None
) -> Dict[str, Any]:
    """
    Discover a device via SSH and return all information
    """
    result = {
        "success": False,
        "device_info": {},
        "interfaces": [],
        "neighbors": [],
        "error": None
    }
    
    discovery = SSHDiscovery(hostname, username, password, enable_password)
    
    try:
        # Connect
        if not discovery.connect():
            result["error"] = "Failed to connect"
            return result
        
        # Get device info
        result["device_info"] = discovery.get_device_info()
        
        # Get interfaces
        result["interfaces"] = discovery.get_interfaces()
        
        # Get neighbors
        result["neighbors"] = discovery.get_neighbors()
        
        result["success"] = True
        
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"Error discovering device {hostname}: {str(e)}")
    
    finally:
        discovery.disconnect()
    
    return result
