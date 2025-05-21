import socket
import threading
import time
import asyncio
import msgpack
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from Encryption.Encryption import send_initiation_to_server
from Encryption.Encryption import create_initiation_message
from Encryption.Encryption import consume_responder_message
from Encryption.Encryption import finalize_transport_keys
from Encryption.Encryption import create_transport_message
from Encryption.Encryption import consume_transport_message

from protocol.Codec import Codec


class ChatClientProtocol(asyncio.DatagramProtocol):

    def __init__(self, ui_callback=None, encrypted=None):
        self.transport = None
        self.builder = MessageBuilder()
        self.handler = ResponseHandler()
        self.server_address = ('csc4026z.link', 51825)
        '''Note the value of True'''
        self.encrypted = encrypted
        self.ui_callback = ui_callback

        # WireGuard state
        self.send_key = None
        self.recv_key = None
        self.receiver_index = None
        self.sender_index = None
        self.T_recv = 0
        self.N_recv = 0
        self.handshake_hash = None
        self.N_send = 0

    def set_ecryption_true(self):
        self.encrypted = True

    def connection_made(self, transport):
        self.transport = transport
        #print("Connection made!")

        if self.encrypted:
            '''In the form of Bytes'''
            initiation_msg, ephemeral_private, client_private_key, chain_key, handshake_hash = create_initiation_message()
            #print(ephemeral_private, chain_key, handshake_hash, client_private_key)
            response = send_initiation_to_server(initiation_msg)

            if response is None:
                print("Handshake failed. No response from server.")

            result = consume_responder_message(response, ephemeral_private, client_private_key, chain_key, handshake_hash)
            if result:
                T_send, T_recv, N_send, N_recv = finalize_transport_keys(result['chain_key'])
                
                self.send_key = T_send
                self.recv_key = T_recv
                self.receiver_index=result['server_index']
                self.handshake_hash=result['handshake_hash']
                self.N_send = N_send
                self.N_recv = N_recv

                payload_dict = self.builder.CONNECT_request()
                payload = msgpack.packb(payload_dict, use_bin_type = True)

                transport_msg, N_send = create_transport_message(
                    T_I_send = T_send,
                    N_I_send= N_send,
                    receiver_index=result['server_index'],
                    payload = payload
                )
                
                self.send(transport_msg)

        else:
            '''Returns a dictionary'''
            connect_msg = self.builder.CONNECT_request()
            self.send(connect_msg)

    def datagram_received(self, data, addr):
        # Need to change this to call on encryption consume_responder_message
        if self.encrypted:
            result = consume_transport_message(
                message = data,
                T_I_recv=self.recv_key,
                N_I_recv=self.N_recv,
                hash = self.handshake_hash
            )

            if result:
                plain_text, self.N_recv = result
                print(f"Received decrypted payload: {plain_text}")
                self.handler.handle(plain_text)
                if self.handler.session:
                    self.builder.setSession(self.handler.session)
                if self.ui_callback:
                    self.ui_callback(self.handler.latest_response)
            else:
                print("❌ Failed to decrypt transport message")
        else:
            self.handler.handle(data)
            if self.handler.session:
                self.builder.setSession(self.handler.session)
            if self.ui_callback:
                self.ui_callback(self.handler.latest_response)

    def send(self, message, initiation = False):
        '''Encrypted messages -> Bytes.
            Nonencrypted messages -> Dictionary.'''
        if self.encrypted:
            if isinstance(message, bytes):
                self.transport.sendto(message)
            else:
                packed = msgpack.packb(message, use_bin_type=True)
                encrypted_msg, self.N_send = create_transport_message(
                    T_I_send=self.send_key,
                    N_I_send=self.N_send,
                    receiver_index=self.receiver_index,
                    payload=packed
                )
                self.transport.sendto(encrypted_msg)
        else:
            '''Dict -> Bytes'''
            encoded = Codec.encode(message)
            self.transport.sendto(encoded)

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
    port = 51820 #for purposes of playung around
    #encrypted = input("Connect using encryption? (y/n): ").strip().lower() == "y"
    
    '''if encrypted:
        port = 51820
        enc = True
    else:
        port = 51825

    print(enc, port)'''

    transport, chatProtocol = await loop.create_datagram_endpoint(
        lambda:ChatClientProtocol(),
        remote_addr= ('csc4026z.link', port)
    )

    asyncio.create_task(ping_loop(chatProtocol))
    await user_input_loop(chatProtocol)

    transport.close()

if __name__=="__main__":
    asyncio.run(main())