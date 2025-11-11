"""
SNMP-based network discovery module
"""
import logging
from typing import Dict, List, Optional
from pysnmp.hlapi import *

logger = logging.getLogger(__name__)


class SNMPDiscovery:
    """SNMP-based device discovery"""
    
    def __init__(self, target_ip: str, community: str = "public", version: str = "2c", timeout: int = 5):
        self.target_ip = target_ip
        self.community = community
        self.version = version
        self.timeout = timeout
    
    def get_system_info(self) -> Optional[Dict]:
        """Get basic system information"""
        try:
            oids = {
                "sysDescr": "1.3.6.1.2.1.1.1.0",
                "sysName": "1.3.6.1.2.1.1.5.0",
                "sysLocation": "1.3.6.1.2.1.1.6.0",
                "sysUpTime": "1.3.6.1.2.1.1.3.0",
            }
            
            system_info = {}
            
            for name, oid in oids.items():
                iterator = getCmd(
                    SnmpEngine(),
                    CommunityData(self.community),
                    UdpTransportTarget((self.target_ip, 161), timeout=self.timeout),
                    ContextData(),
                    ObjectType(ObjectIdentity(oid))
                )
                
                errorIndication, errorStatus, errorIndex, varBinds = next(iterator)
                
                if errorIndication or errorStatus:
                    logger.warning(f"SNMP error for {name}: {errorIndication or errorStatus}")
                    continue
                
                for varBind in varBinds:
                    system_info[name] = str(varBind[1])
            
            return system_info if system_info else None
        
        except Exception as e:
            logger.error(f"Error getting system info from {self.target_ip}: {str(e)}")
            return None
    
    def get_interfaces(self) -> List[Dict]:
        """Get interface information"""
        try:
            interfaces = []
            
            # Walk ifTable (interface table)
            iterator = bulkCmd(
                SnmpEngine(),
                CommunityData(self.community),
                UdpTransportTarget((self.target_ip, 161), timeout=self.timeout),
                ContextData(),
                0, 50,  # Non-repeaters, max-repetitions
                ObjectType(ObjectIdentity('IF-MIB', 'ifDescr')),
                ObjectType(ObjectIdentity('IF-MIB', 'ifType')),
                ObjectType(ObjectIdentity('IF-MIB', 'ifMtu')),
                ObjectType(ObjectIdentity('IF-MIB', 'ifSpeed')),
                ObjectType(ObjectIdentity('IF-MIB', 'ifPhysAddress')),
                ObjectType(ObjectIdentity('IF-MIB', 'ifAdminStatus')),
                ObjectType(ObjectIdentity('IF-MIB', 'ifOperStatus')),
                lexicographicMode=False
            )
            
            for errorIndication, errorStatus, errorIndex, varBinds in iterator:
                if errorIndication or errorStatus:
                    break
                
                interface = {}
                for varBind in varBinds:
                    oid_name = varBind[0].prettyPrint()
                    value = varBind[1].prettyPrint()
                    
                    if 'ifDescr' in oid_name:
                        interface['name'] = value
                    elif 'ifType' in oid_name:
                        interface['type'] = value
                    elif 'ifMtu' in oid_name:
                        interface['mtu'] = int(value)
                    elif 'ifSpeed' in oid_name:
                        interface['speed'] = int(value)
                    elif 'ifPhysAddress' in oid_name:
                        interface['mac_address'] = value
                    elif 'ifOperStatus' in oid_name:
                        interface['status'] = "up" if value == "1" else "down"
                
                if interface:
                    interfaces.append(interface)
            
            return interfaces
        
        except Exception as e:
            logger.error(f"Error getting interfaces from {self.target_ip}: {str(e)}")
            return []
    
    def get_lldp_neighbors(self) -> List[Dict]:
        """Get LLDP neighbor information"""
        try:
            neighbors = []
            
            # Walk LLDP-MIB
            iterator = bulkCmd(
                SnmpEngine(),
                CommunityData(self.community),
                UdpTransportTarget((self.target_ip, 161), timeout=self.timeout),
                ContextData(),
                0, 50,
                ObjectType(ObjectIdentity('LLDP-MIB', 'lldpRemSysName')),
                ObjectType(ObjectIdentity('LLDP-MIB', 'lldpRemPortId')),
                ObjectType(ObjectIdentity('LLDP-MIB', 'lldpRemPortDesc')),
                lexicographicMode=False
            )
            
            for errorIndication, errorStatus, errorIndex, varBinds in iterator:
                if errorIndication or errorStatus:
                    break
                
                neighbor = {}
                for varBind in varBinds:
                    oid_name = varBind[0].prettyPrint()
                    value = varBind[1].prettyPrint()
                    
                    if 'lldpRemSysName' in oid_name:
                        neighbor['remote_system'] = value
                    elif 'lldpRemPortId' in oid_name:
                        neighbor['remote_port'] = value
                    elif 'lldpRemPortDesc' in oid_name:
                        neighbor['remote_port_desc'] = value
                
                if neighbor:
                    neighbors.append(neighbor)
            
            return neighbors
        
        except Exception as e:
            logger.error(f"Error getting LLDP neighbors from {self.target_ip}: {str(e)}")
            return []
    
    def discover(self) -> Optional[Dict]:
        """Complete device discovery"""
        try:
            logger.info(f"Starting SNMP discovery for {self.target_ip}")
            
            system_info = self.get_system_info()
            if not system_info:
                return None
            
            interfaces = self.get_interfaces()
            neighbors = self.get_lldp_neighbors()
            
            return {
                "ip_address": self.target_ip,
                "system_info": system_info,
                "interfaces": interfaces,
                "neighbors": neighbors,
                "discovery_method": "snmp"
            }
        
        except Exception as e:
            logger.error(f"Error in SNMP discovery for {self.target_ip}: {str(e)}")
            return None
