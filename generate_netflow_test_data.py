#!/usr/bin/env python3
"""
NetFlow v5 Test Data Generator

This script generates synthetic NetFlow v5 packets and sends them to the flow collector
for testing purposes. It simulates realistic ISP customer traffic patterns.
"""

import socket
import struct
import time
import random
from datetime import datetime

# NetFlow v5 Configuration
COLLECTOR_IP = "127.0.0.1"
COLLECTOR_PORT = 2055

# Simulated network configuration
ROUTER_IP = "192.168.1.1"  # Exporter IP
CUSTOMER_SUBNETS = [
    "10.0.1.0/24",   # Residential customers
    "10.0.2.0/24",   # Business customers
    "10.0.3.0/24",   # Mobile customers
]

# Common services
SERVICES = [
    {"name": "HTTP", "port": 80, "protocol": 6},
    {"name": "HTTPS", "port": 443, "protocol": 6},
    {"name": "DNS", "port": 53, "protocol": 17},
    {"name": "SMTP", "port": 25, "protocol": 6},
    {"name": "SSH", "port": 22, "protocol": 6},
    {"name": "FTP", "port": 21, "protocol": 6},
    {"name": "STREAMING", "port": 8080, "protocol": 6},
    {"name": "GAMING", "port": 27015, "protocol": 17},
    {"name": "VoIP", "port": 5060, "protocol": 17},
]

# Internet destination IPs (simulated popular services)
INTERNET_IPS = [
    "8.8.8.8",         # Google DNS
    "1.1.1.1",         # Cloudflare DNS
    "172.217.14.206",  # Google
    "151.101.1.140",   # Reddit
    "104.244.42.129",  # Twitter
    "157.240.1.35",    # Facebook
    "13.107.42.14",    # Microsoft
    "23.185.0.2",      # Akamai CDN
]


def ip_to_int(ip_str):
    """Convert IP address string to 32-bit integer."""
    return struct.unpack("!I", socket.inet_aton(ip_str))[0]


def generate_customer_ip(subnet):
    """Generate a random customer IP from the subnet."""
    network, mask = subnet.split('/')
    network_int = ip_to_int(network)
    host_bits = 32 - int(mask)
    host_part = random.randint(1, (1 << host_bits) - 2)
    return socket.inet_ntoa(struct.pack("!I", network_int + host_part))


def create_netflow_v5_header(flow_count, uptime):
    """Create NetFlow v5 header (24 bytes)."""
    version = 5
    count = flow_count
    sys_uptime = uptime
    unix_secs = int(time.time())
    unix_nsecs = int((time.time() % 1) * 1_000_000_000)
    flow_sequence = random.randint(0, 1000000)
    engine_type = 0
    engine_id = 0
    sampling_interval = 0  # No sampling
    
    header = struct.pack(
        "!HHIIIIBBH",
        version,          # Version
        count,            # Count of flow records
        sys_uptime,       # System uptime (ms)
        unix_secs,        # Unix seconds
        unix_nsecs,       # Unix nanoseconds
        flow_sequence,    # Flow sequence number
        engine_type,      # Engine type
        engine_id,        # Engine ID
        sampling_interval # Sampling interval
    )
    return header


def create_netflow_v5_record(src_ip, dst_ip, src_port, dst_port, protocol, bytes_count, packets, uptime):
    """Create a NetFlow v5 flow record (48 bytes)."""
    src_addr = ip_to_int(src_ip)
    dst_addr = ip_to_int(dst_ip)
    nexthop = 0  # Next hop router
    input_interface = random.randint(1, 10)
    output_interface = random.randint(1, 10)
    
    # Flow duration (random between 1-300 seconds)
    duration_ms = random.randint(1000, 300000)
    first = max(0, uptime - duration_ms)  # Ensure non-negative
    last = uptime
    
    dPkts = packets
    dOctets = bytes_count
    srcport = src_port
    dstport = dst_port
    pad1 = 0
    tcp_flags = random.choice([0x02, 0x12, 0x18, 0x10])  # SYN, SYN-ACK, PSH-ACK, ACK
    prot = protocol
    tos = 0  # Type of Service
    src_as = 0  # Source AS
    dst_as = 0  # Destination AS
    src_mask = 24  # Source subnet mask
    dst_mask = 24  # Destination subnet mask
    pad2 = 0
    
    # NetFlow v5 record format: 48 bytes per Cisco spec
    # Format: !IIIHHIIIIHHxBBBHHBBxx (18 fields + padding = 48 bytes)
    record = struct.pack(
        "!IIIHHIIIIHHxBBBHHBBxx",
        src_addr,        # Source IP (4 bytes) [0:4]
        dst_addr,        # Destination IP (4 bytes) [4:8]
        nexthop,         # Next hop (4 bytes) [8:12]
        input_interface, # Input SNMP index (2 bytes) [12:14]
        output_interface,# Output SNMP index (2 bytes) [14:16]
        dPkts,           # Packets in flow (4 bytes) [16:20]
        dOctets,         # Octets/bytes (4 bytes) [20:24]
        first,           # SysUptime at flow start (4 bytes) [24:28]
        last,            # SysUptime at flow end (4 bytes) [28:32]
        srcport,         # TCP/UDP source port (2 bytes) [32:34]
        dstport,         # TCP/UDP dest port (2 bytes) [34:36]
                         # Pad1 (1 byte) [36:37] - 'x' in format
        tcp_flags,       # Cumulative TCP flags (1 byte) [37:38]
        prot,            # IP protocol type (1 byte) [38:39]
        tos,             # IP TOS (1 byte) [39:40]
        src_as,          # Source BGP AS (2 bytes) [40:42]
        dst_as,          # Dest BGP AS (2 bytes) [42:44]
        src_mask,        # Source address prefix mask (1 byte) [44:45]
        dst_mask,        # Destination address prefix mask (1 byte) [45:46]
                         # Pad2 (2 bytes) [46:48] - 'xx' in format
    )
    return record


def generate_traffic_pattern():
    """Generate a realistic traffic pattern."""
    patterns = []
    
    # Heavy downloader (streaming/downloads)
    customer_ip = generate_customer_ip(random.choice(CUSTOMER_SUBNETS))
    for _ in range(5):
        service = random.choice([s for s in SERVICES if s['name'] in ['HTTPS', 'STREAMING']])
        patterns.append({
            'src_ip': random.choice(INTERNET_IPS),
            'dst_ip': customer_ip,
            'src_port': service['port'],
            'dst_port': random.randint(49152, 65535),
            'protocol': service['protocol'],
            'bytes': random.randint(10_000_000, 100_000_000),  # 10-100 MB
            'packets': random.randint(10000, 100000),
        })
    
    # Normal browsing
    for _ in range(10):
        customer_ip = generate_customer_ip(random.choice(CUSTOMER_SUBNETS))
        service = random.choice([s for s in SERVICES if s['name'] in ['HTTP', 'HTTPS', 'DNS']])
        patterns.append({
            'src_ip': customer_ip,
            'dst_ip': random.choice(INTERNET_IPS),
            'src_port': random.randint(49152, 65535),
            'dst_port': service['port'],
            'protocol': service['protocol'],
            'bytes': random.randint(10000, 1_000_000),  # 10 KB - 1 MB
            'packets': random.randint(10, 1000),
        })
    
    # Gaming/VoIP (small packets, low bandwidth)
    customer_ip = generate_customer_ip(random.choice(CUSTOMER_SUBNETS))
    for _ in range(3):
        service = random.choice([s for s in SERVICES if s['name'] in ['GAMING', 'VoIP']])
        patterns.append({
            'src_ip': customer_ip,
            'dst_ip': random.choice(INTERNET_IPS),
            'src_port': random.randint(49152, 65535),
            'dst_port': service['port'],
            'protocol': service['protocol'],
            'bytes': random.randint(1000, 50000),  # 1-50 KB
            'packets': random.randint(100, 500),
        })
    
    return patterns


def send_netflow_packets(num_iterations=10, delay=2):
    """Send NetFlow v5 packets to the collector."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    
    print(f"NetFlow v5 Test Generator")
    print(f"=" * 50)
    print(f"Collector: {COLLECTOR_IP}:{COLLECTOR_PORT}")
    print(f"Exporter IP: {ROUTER_IP}")
    print(f"Iterations: {num_iterations}")
    print(f"Delay: {delay}s between packets")
    print("=" * 50)
    
    uptime = 0
    total_flows = 0
    
    for iteration in range(num_iterations):
        uptime += delay * 1000  # Convert to milliseconds
        
        # Generate traffic pattern
        flows = generate_traffic_pattern()
        
        # NetFlow v5 supports up to 30 records per packet
        max_records_per_packet = 30
        
        for i in range(0, len(flows), max_records_per_packet):
            batch = flows[i:i + max_records_per_packet]
            
            # Create header
            header = create_netflow_v5_header(len(batch), uptime)
            
            # Create records
            records = b''
            for flow in batch:
                record = create_netflow_v5_record(
                    flow['src_ip'],
                    flow['dst_ip'],
                    flow['src_port'],
                    flow['dst_port'],
                    flow['protocol'],
                    flow['bytes'],
                    flow['packets'],
                    uptime
                )
                records += record
            
            # Send packet
            packet = header + records
            sock.sendto(packet, (COLLECTOR_IP, COLLECTOR_PORT))
            total_flows += len(batch)
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Iteration {iteration + 1}/{num_iterations}: "
                  f"Sent {len(batch)} flows (Total: {total_flows})")
        
        if iteration < num_iterations - 1:
            time.sleep(delay)
    
    sock.close()
    
    print("=" * 50)
    print(f"✓ Complete! Sent {total_flows} total flows")
    print(f"\nCheck flow collector stats:")
    print(f"  curl http://localhost:8000/api/v1/flows/stats | jq")
    print(f"\nView top talkers:")
    print(f"  curl http://localhost:8000/api/v1/flows/top-talkers | jq")
    print(f"\nOpen Flow Analysis UI:")
    print(f"  http://localhost:3000/flows")


if __name__ == "__main__":
    import sys
    
    iterations = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    delay = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    
    try:
        send_netflow_packets(iterations, delay)
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
