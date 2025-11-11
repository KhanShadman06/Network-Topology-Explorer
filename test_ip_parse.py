import struct
import socket

# Test IP: 10.0.1.100
test_ip = "10.0.1.100"

# Method 1: inet_aton -> unpack
ip_bytes = socket.inet_aton(test_ip)
ip_int = struct.unpack('!I', ip_bytes)[0]
print(f"IP: {test_ip}")
print(f"Bytes: {ip_bytes.hex()}")
print(f"Integer: {ip_int} (0x{ip_int:08x})")

# Method 2: Reverse - pack -> inet_ntoa
reconstructed = socket.inet_ntoa(struct.pack('!I', ip_int))
print(f"Reconstructed: {reconstructed}")

# What if we used wrong byte order?
ip_int_wrong = struct.unpack('<I', ip_bytes)[0]
print(f"\nWrong byte order int: {ip_int_wrong} (0x{ip_int_wrong:08x})")
wrong_ip = socket.inet_ntoa(struct.pack('!I', ip_int_wrong))
print(f"Wrong result: {wrong_ip}")
