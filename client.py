import socket
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

builder = MessageBuilder()
handler = ResponseHandler()

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_address = (('csc4026z.link', 51825))
sock.settimeout(5.0)

#Connect to server
connect_msg = builder.CONNECT_request()
sock.sendto(Codec.encode(connect_msg), server_address)

#Handle connection response
try:
    data, addr = sock.recvfrom(4096)
    decoded = Codec.decode(data)
    handler.handle(data)

    if handler.session:
        builder.setSession(handler.session)
    else:
        print('Failed to obtain session ID')
except socket.timeout:
    print('No response from server')
    exit(1)