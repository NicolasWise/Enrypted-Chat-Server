import socket
import threading
import time
import asyncio
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
# from Encryption.Encryption import send_initiation_to_server
# from Encryption.Encryption import create_test_initiation_message
from protocol.Codec import Codec


class ChatClientProtocol(asyncio.DatagramProtocol):

    def __init__(self, ui_callback=None, handler=None):
        self.transport = None
        self.builder = MessageBuilder()
        self.handler = handler or ResponseHandler()
        self.server_address = ('csc4026z.link', 51825)
        # self.encrypted = False
        self.ui_callback = ui_callback

        # WireGuard state
        self.send_key = None
        self.recv_key = None
        self.receiver_index = None
        self.sender_index = None

    def connection_made(self, transport):
        self.transport = transport
        #print("Connection made!")

        connect_msg = self.builder.CONNECT_request()
        self.send(connect_msg)

        '''if self.encrypted:
            # In the form of Bytes
            initiation_msg, ephemeral_private, chain_key, handshake_hash, client_private_key = create_test_initiation_message()
            print(ephemeral_private, chain_key, handshake_hash, client_private_key)
            self.send(initiation_msg)
        else:
            # Returns a dictionary
            connect_msg = self.builder.CONNECT_request()
            self.send(connect_msg)'''

    def datagram_received(self, data, addr):
        # Need to change this to call on encryption consume_responder_message
        self.handler.handle(data)
        if self.handler.session:
            self.builder.setSession(self.handler.session)
        if self.ui_callback:
            self.ui_callback(self.handler.latest_response)

    def send(self, message):
        '''Encrypted messages -> Bytes.
            Nonencrypted messages -> Dictionary.'''
        encoded = Codec.encode(message)
        self.transport.sendto(encoded)
        
        '''if self.encrypted:
            self.transport.sendto(message)
        else:
            # Dict -> Bytes
            encoded = Codec.encode(message)
            self.transport.sendto(encoded)'''

async def ping_loop(protocol):
    while True:
        await asyncio.sleep(30)
        if protocol.builder.session:
            protocol.send(protocol.builder.PING_request())

async def user_input_loop(protocol):
    loop = asyncio.get_event_loop()
    while True:
        print("\n--- Chat Actions ---")
        print("1. Set Username")
        # Must handle 'more available channels'
        print("2. List Channels")
        print("3. Create Channel")
        print("4. Join Channel")
        print("5. Leave Channel")
        print("6. Channel Info")
        print("7. Send Channel Message")
        # Must handle 'more available users'
        print("8. List Users")
        print("9. WHOIS")
        print("10. WHOAMI")
        print("11. Send Direct Message")
        print("0. Exit")

        choice = await loop.run_in_executor(None, input, "Select an action: \n")

        if choice == "1":
            username = await loop.run_in_executor(None, input,"Enter new username (start with 'clear-'): ")
            protocol.send(protocol.builder.SET_USERNAME_request(username))
            
        elif choice == "2":
            protocol.send(protocol.builder.CHANNEL_LIST_request())
            
        elif choice == "3":
            name = await loop.run_in_executor(None, input,"Channel name: ")
            desc = await loop.run_in_executor(None, input,"Channel description: ")
            protocol.send(protocol.builder.CHANNEL_CREATE_request(name, desc))
            
        elif choice == "4":
            name = await loop.run_in_executor(None, input,"Channel to join: ") 
            protocol.send(protocol.builder.CHANNEL_JOIN_request(name))
            
        elif choice == "5":
            name = await loop.run_in_executor(None, input,"Channel to leave: ")
            protocol.send(protocol.builder.CHANNEL_LEFT_request(name))
            
        elif choice == "6":
            name = await loop.run_in_executor(None, input,"Channel name: ")
            protocol.send(protocol.builder.CHANNEL_INFO_request(name))
            
        elif choice == "7":
            channel = await loop.run_in_executor(None, input,"Channel name: ")
            message = await loop.run_in_executor(None, input,"Your message: ")
            protocol.send(protocol.builder.CHANNEL_MESSAGE_request(channel, message))
            
        elif choice == "8":
            channel = await loop.run_in_executor(None, input,"Enter channel name (or leave blank for all): ")
            protocol.send(protocol.builder.USER_LIST_request(channel if channel else None))
            
        elif choice == "9":
            user = await loop.run_in_executor(None, input,"Username to lookup: ")
            protocol.send(protocol.builder.WHOIS_request(user))
            
        elif choice == "10":
            protocol.send(protocol.builder.CHANNEL_INFO_WHOAMI_request())
          
        elif choice == "11":
            to = await loop.run_in_executor(None, input,"Send DM to user: ")
            message = await loop.run_in_executor(None, input,"Your message: ")
            protocol.send(protocol.builder.USER_MESSAGE_request(to, message))

        elif choice == "0":
            protocol.send(protocol.builder.DISCONNECT_request())
            print("Disconnected.")
            await asyncio.sleep(1)
            break

        else:
            print("Invalid option. Try again.")


async def main():
    loop = asyncio.get_running_loop()

    enc = False
    encrypted = input("Connect using encryption? (y/n): ").strip().lower() == "y"
    
    if encrypted:
        port = 51820
        enc = True
    else:
        port = 51825

    print(enc, port)

    transport, chatProtocol = await loop.create_datagram_endpoint(
        lambda:ChatClientProtocol(enc),
        remote_addr= ('csc4026z.link', port)
    )

    asyncio.create_task(ping_loop(chatProtocol))
    await user_input_loop(chatProtocol)

    transport.close()

if __name__=="__main__":
    asyncio.run(main())