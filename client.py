import msgpack 
import socket
import random

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.connect(('csc4026z.link', 51825))
sock.send(msgpack.packb({'session': 1, 'request_type':3, 'request_handle': random.randint(0, 2**32 - 1)}))
data, addr = sock.recvfrom(4096)
print(msgpack.unpackb(data))
