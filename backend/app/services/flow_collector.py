"""
NetFlow/sFlow/IPFIX Collector Service

Listens for flow data on UDP ports and stores to database.
Supports:
- NetFlow v5
- NetFlow v9
- IPFIX (NetFlow v10)
- sFlow v5

Architecture:
- Async UDP listeners for high-throughput
- Batch inserts to database
- Protocol parsers for each flow type
"""
import asyncio
import logging
import struct
import socket
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from ipaddress import ip_address
import uuid

from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.db.models.flow_record import FlowRecord
from app.db.models.device import Device
from app.db import base  # Import base to ensure all models are registered
from app.core.config import settings

logger = logging.getLogger(__name__)


class NetFlowV5Parser:
    """Parser for NetFlow v5 packets"""
    
    # NetFlow v5 header: 24 bytes
    HEADER_FORMAT = '!HHIIIIBBH'
    # NetFlow v5 record: 48 bytes per flow  
    # Using 48B to unpack all bytes, then manually parse fields
    RECORD_FORMAT = '!48s'
    
    PROTOCOL_MAP = {
        1: 'ICMP',
        6: 'TCP',
        17: 'UDP',
        47: 'GRE',
        50: 'ESP',
        51: 'AH',
        89: 'OSPF'
    }
    
    @staticmethod
    def parse(data: bytes, exporter_ip: str) -> List[Dict[str, Any]]:
        """Parse NetFlow v5 packet"""
        try:
            if len(data) < 24:
                logger.warning(f"NetFlow v5 packet too small: {len(data)} bytes")
                return []
            
            # Parse header
            header = struct.unpack(NetFlowV5Parser.HEADER_FORMAT, data[:24])
            version = header[0]
            count = header[1]  # Number of flow records
            sys_uptime = header[2]
            unix_secs = header[3]
            unix_nsecs = header[4]
            flow_sequence = header[5]
            engine_type = header[6]
            engine_id = header[7]
            sampling_interval = header[8]
            
            if version != 5:
                logger.warning(f"Expected NetFlow v5, got version {version}")
                return []
            
            flows = []
            offset = 24
            
            for i in range(count):
                if offset + 48 > len(data):
                    logger.warning(f"NetFlow v5: Incomplete flow record {i}")
                    break
                
                # Unpack as raw 48 bytes then parse individual fields
                record_bytes = data[offset:offset+48]
                
                # Parse fields manually (NetFlow v5 specification)
                src_addr = struct.unpack('!I', record_bytes[0:4])[0]
                dst_addr = struct.unpack('!I', record_bytes[4:8])[0]
                nexthop_addr = struct.unpack('!I', record_bytes[8:12])[0]
                input_if = struct.unpack('!H', record_bytes[12:14])[0]
                output_if = struct.unpack('!H', record_bytes[14:16])[0]
                packets = struct.unpack('!I', record_bytes[16:20])[0]
                octets = struct.unpack('!I', record_bytes[20:24])[0]
                first_ms = struct.unpack('!I', record_bytes[24:28])[0]
                last_ms = struct.unpack('!I', record_bytes[28:32])[0]
                src_port = struct.unpack('!H', record_bytes[32:34])[0]
                dst_port = struct.unpack('!H', record_bytes[34:36])[0]
                # byte 36 is pad
                tcp_flags = struct.unpack('!B', record_bytes[37:38])[0]
                protocol = struct.unpack('!B', record_bytes[38:39])[0]
                tos = struct.unpack('!B', record_bytes[39:40])[0]
                src_as = struct.unpack('!H', record_bytes[40:42])[0]
                dst_as = struct.unpack('!H', record_bytes[42:44])[0]
                src_mask = struct.unpack('!B', record_bytes[44:45])[0]
                dst_mask = struct.unpack('!B', record_bytes[45:46])[0]
                # bytes 46-47 are pad
                
                src_ip = socket.inet_ntoa(struct.pack('!I', src_addr))
                dst_ip = socket.inet_ntoa(struct.pack('!I', dst_addr))
                next_hop = socket.inet_ntoa(struct.pack('!I', nexthop_addr))
                
                # Calculate flow timestamps properly
                # first_ms and last_ms are milliseconds since system boot
                # We need to calculate absolute time: current_time - (uptime - flow_time)
                current_timestamp = datetime.fromtimestamp(unix_secs)
                
                # Convert uptime and flow times to seconds
                uptime_secs = sys_uptime / 1000.0
                first_secs = first_ms / 1000.0
                last_secs = last_ms / 1000.0
                
                # Calculate absolute timestamps
                # If flow times are larger than uptime, they wrapped around - use current time
                if first_secs <= uptime_secs:
                    flow_start_time = current_timestamp - timedelta(seconds=(uptime_secs - first_secs))
                else:
                    flow_start_time = current_timestamp
                    
                if last_secs <= uptime_secs:
                    flow_end_time = current_timestamp - timedelta(seconds=(uptime_secs - last_secs))
                else:
                    flow_end_time = current_timestamp
                
                # Calculate duration in milliseconds (cap at reasonable value)
                if last_ms > first_ms:
                    duration_ms = min(last_ms - first_ms, 3600000)  # Cap at 1 hour
                else:
                    duration_ms = 1000  # Default to 1 second if invalid
                
                flow = {
                    'flow_type': 'netflow_v5',
                    'exporter_ip': exporter_ip,
                    'src_ip': src_ip,
                    'dst_ip': dst_ip,
                    'next_hop_ip': next_hop,
                    'input_snmp_index': input_if,
                    'output_snmp_index': output_if,
                    'packets': packets,
                    'bytes': octets,
                    'flow_start': flow_start_time,
                    'flow_end': flow_end_time,
                    'src_port': src_port,
                    'dst_port': dst_port,
                    'tcp_flags': tcp_flags,
                    'protocol_number': protocol,
                    'protocol': NetFlowV5Parser.PROTOCOL_MAP.get(protocol, f'PROTO-{protocol}'),
                    'tos': tos,
                    'src_as': src_as,
                    'dst_as': dst_as,
                    'timestamp': current_timestamp,
                    'sampling_rate': (sampling_interval >> 14) if sampling_interval > 0 else 1,
                    'duration_ms': duration_ms
                }
                
                # Calculate bandwidth rates
                duration_secs = duration_ms / 1000.0
                if duration_secs > 0:
                    flow['bps'] = (octets * 8) / duration_secs
                    flow['pps'] = packets / duration_secs
                else:
                    flow['bps'] = 0
                    flow['pps'] = 0
                
                flows.append(flow)
                offset += 48
            
            logger.debug(f"Parsed {len(flows)} NetFlow v5 records from {exporter_ip}")
            return flows
            
        except Exception as e:
            logger.error(f"Error parsing NetFlow v5 packet: {e}")
            return []


class SFlowV5Parser:
    """Parser for sFlow v5 packets"""
    
    @staticmethod
    def parse(data: bytes, exporter_ip: str) -> List[Dict[str, Any]]:
        """
        Parse sFlow v5 packet
        Note: sFlow is more complex - this is a simplified parser
        """
        try:
            if len(data) < 28:
                logger.warning(f"sFlow packet too small: {len(data)} bytes")
                return []
            
            # Parse basic sFlow header
            version = struct.unpack('!I', data[0:4])[0]
            if version != 5:
                logger.warning(f"Expected sFlow v5, got version {version}")
                return []
            
            agent_ip_type = struct.unpack('!I', data[4:8])[0]
            if agent_ip_type == 1:  # IPv4
                agent_ip = socket.inet_ntoa(data[8:12])
            else:
                agent_ip = exporter_ip
            
            # For now, return basic info
            # Full sFlow parsing requires handling multiple sample types
            flows = [{
                'flow_type': 'sflow_v5',
                'exporter_ip': exporter_ip,
                'timestamp': datetime.utcnow(),
                # sFlow samples would be parsed here
            }]
            
            logger.debug(f"Received sFlow v5 packet from {exporter_ip}")
            return flows
            
        except Exception as e:
            logger.error(f"Error parsing sFlow packet: {e}")
            return []


class FlowCollectorService:
    """
    Flow collector service that listens for NetFlow and sFlow packets
    """
    
    def __init__(
        self,
        netflow_port: int = 2055,
        sflow_port: int = 6343,
        batch_size: int = 100,
        batch_timeout: int = 5
    ):
        self.netflow_port = netflow_port
        self.sflow_port = sflow_port
        self.batch_size = batch_size
        self.batch_timeout = batch_timeout
        self.flow_batch: List[Dict[str, Any]] = []
        self.last_flush = datetime.utcnow()
        self.stats = {
            'total_packets': 0,
            'total_flows': 0,
            'netflow_packets': 0,
            'sflow_packets': 0,
            'errors': 0
        }
    
    async def start(self):
        """Start the flow collector service"""
        logger.info(f"Starting Flow Collector Service")
        logger.info(f"NetFlow listening on UDP port {self.netflow_port}")
        logger.info(f"sFlow listening on UDP port {self.sflow_port}")
        
        # Start both UDP listeners
        tasks = [
            asyncio.create_task(self._listen_netflow()),
            asyncio.create_task(self._listen_sflow()),
            asyncio.create_task(self._periodic_flush())
        ]
        
        await asyncio.gather(*tasks)
    
    async def _listen_netflow(self):
        """Listen for NetFlow packets on UDP"""
        loop = asyncio.get_event_loop()
        
        # Create UDP socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setblocking(False)
        
        try:
            sock.bind(('0.0.0.0', self.netflow_port))
            logger.info(f"NetFlow collector bound to port {self.netflow_port}")
            
            while True:
                data, addr = await loop.sock_recvfrom(sock, 65535)
                exporter_ip = addr[0]
                
                self.stats['total_packets'] += 1
                self.stats['netflow_packets'] += 1
                
                # Parse NetFlow packet
                flows = NetFlowV5Parser.parse(data, exporter_ip)
                
                if flows:
                    self.stats['total_flows'] += len(flows)
                    await self._add_flows(flows, exporter_ip)
                
        except Exception as e:
            logger.error(f"Error in NetFlow listener: {e}")
            self.stats['errors'] += 1
        finally:
            sock.close()
    
    async def _listen_sflow(self):
        """Listen for sFlow packets on UDP"""
        loop = asyncio.get_event_loop()
        
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setblocking(False)
        
        try:
            sock.bind(('0.0.0.0', self.sflow_port))
            logger.info(f"sFlow collector bound to port {self.sflow_port}")
            
            while True:
                data, addr = await loop.sock_recvfrom(sock, 65535)
                exporter_ip = addr[0]
                
                self.stats['total_packets'] += 1
                self.stats['sflow_packets'] += 1
                
                # Parse sFlow packet
                flows = SFlowV5Parser.parse(data, exporter_ip)
                
                if flows:
                    self.stats['total_flows'] += len(flows)
                    await self._add_flows(flows, exporter_ip)
                
        except Exception as e:
            logger.error(f"Error in sFlow listener: {e}")
            self.stats['errors'] += 1
        finally:
            sock.close()
    
    async def _add_flows(self, flows: List[Dict[str, Any]], exporter_ip: str):
        """Add flows to batch for insertion"""
        # Find device by exporter IP
        db = SessionLocal()
        try:
            device = db.query(Device).filter(Device.ip_address == exporter_ip).first()
            if not device:
                logger.warning(f"Unknown device exporting flows: {exporter_ip}")
                device_id = None
            else:
                device_id = device.id
            
            for flow in flows:
                flow['device_id'] = device_id
                self.flow_batch.append(flow)
            
            # Flush if batch is full
            if len(self.flow_batch) >= self.batch_size:
                await self._flush_flows()
                
        finally:
            db.close()
    
    async def _flush_flows(self):
        """Flush accumulated flows to database"""
        if not self.flow_batch:
            return
        
        db = SessionLocal()
        try:
            flow_records = []
            for flow_data in self.flow_batch:
                if flow_data.get('device_id'):  # Only store flows from known devices
                    flow_record = FlowRecord(**flow_data)
                    flow_records.append(flow_record)
            
            if flow_records:
                db.bulk_save_objects(flow_records)
                db.commit()
                logger.info(f"Stored {len(flow_records)} flow records to database")
            
            self.flow_batch.clear()
            self.last_flush = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error flushing flows to database: {e}")
            db.rollback()
            self.stats['errors'] += 1
        finally:
            db.close()
    
    async def _periodic_flush(self):
        """Periodically flush flows even if batch not full"""
        while True:
            await asyncio.sleep(self.batch_timeout)
            
            time_since_flush = (datetime.utcnow() - self.last_flush).total_seconds()
            if time_since_flush >= self.batch_timeout and self.flow_batch:
                await self._flush_flows()
            
            # Log statistics
            if self.stats['total_packets'] > 0:
                logger.info(
                    f"Flow Collector Stats: "
                    f"Packets={self.stats['total_packets']}, "
                    f"Flows={self.stats['total_flows']}, "
                    f"NetFlow={self.stats['netflow_packets']}, "
                    f"sFlow={self.stats['sflow_packets']}, "
                    f"Errors={self.stats['errors']}"
                )
    
    def get_stats(self) -> Dict[str, int]:
        """Get collector statistics"""
        return self.stats.copy()


# Standalone runner
async def main():
    """Main entry point for flow collector"""
    collector = FlowCollectorService(
        netflow_port=getattr(settings, 'NETFLOW_COLLECTOR_PORT', 2055),
        sflow_port=getattr(settings, 'SFLOW_COLLECTOR_PORT', 6343),
        batch_size=100,
        batch_timeout=5
    )
    
    await collector.start()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(main())
