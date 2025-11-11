import socket
import struct

# Listen on port 2099 (different from collector)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(('0.0.0.0', 2099))

print("Listening for NetFlow on port 2099...")
print("Send test data with: python3 generate_netflow_test_data.py 1")

data, addr = sock.recvfrom(2048)
print(f"\nReceived {len(data)} bytes from {addr}")

# Parse header
header = struct.unpack('!HHIIIIBBH', data[:24])
version, count = header[0], header[1]
print(f"NetFlow v{version}, {count} records\n")

# Parse first record
offset = 24
record = data[offset:offset+48]
print(f"First record hex: {record.hex()}")
print(f"First 12 bytes (IPs): {record[:12].hex()}")

# Extract IPs
src_ip_int = struct.unpack('!I', record[0:4])[0]
dst_ip_int = struct.unpack('!I', record[4:8])[0]
print(f"\nSrc IP int: {src_ip_int} (0x{src_ip_int:08x})")
print(f"Dst IP int: {dst_ip_int} (0x{dst_ip_int:08x})")

# Convert to IP strings
src_ip = socket.inet_ntoa(struct.pack('!I', src_ip_int))
dst_ip = socket.inet_ntoa(struct.pack('!I', dst_ip_int))
print(f"\nSrc IP: {src_ip}")
print(f"Dst IP: {dst_ip}")
