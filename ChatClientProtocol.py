'''
Nicolas Wise
University of Cape Town
Computer Science, Honours, 2025
'''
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
    ''' Custom asyncio UDP client defines the protocol used to communicate encrypted 
        data with between the server, client and external clients. '''
    def __init__(self, ui_callback=None, encrypted=None):
        '''Parameters: 
            - ui_callback is an function that calls on the ui's list of callback methods.
            Callback methods define how the data presented to the user.
              
            - MessageBuilder defines the format of each message that the server can handle.
            
            - ResponseHandler handles responses from the server and processes them accordingly
            to present the correct data to the user.
            
            - Transport is an instance of the asyncio.Datagram protocol. It creates a UDP socket between
            used for communicating codec data between the server.
            
            - The encrypted variable allows the user to decide to choose between clear text
            or use the Wireguard protocol. '''
        self.transport = None
        self.builder = MessageBuilder()
        self.handler = ResponseHandler()
        self.server_address = ('csc4026z.link', 51825)
        self.encrypted = encrypted
        self.ui_callback = ui_callback

        ''' 
        Wireguard states:
        - send_key / recv_key are keys used for symmetric encryption/decryption handshake.
        - N_send / N_recv are nonces using in the AEAD encryption.
        '''
        self.send_key = None
        self.recv_key = None
        self.receiver_index = None
        self.sender_index = None
        self.T_recv = 0
        self.N_recv = 0
        self.handshake_hash = None
        self.N_send = 0

    '''def set_encryption_true(self):
        self.encrypted = True'''

    def connection_made(self, transport):
        ''' Initialise UDP socket '''
        self.transport = transport

        if self.encrypted:
            '''
            The WireQuard Handshake.
            Create and send initiation method
            '''
            initiation_msg, ephemeral_private, client_private_key, chain_key, handshake_hash = create_initiation_message()
            #print(ephemeral_private, chain_key, handshake_hash, client_private_key)
            response = send_initiation_to_server(initiation_msg)

            if response is None:
                print("Handshake failed. No response from server.")
            '''Consume response from server'''
            result = consume_responder_message(response, ephemeral_private, client_private_key, chain_key, handshake_hash)
            if result:
                '''Obtain, then set WireQuard states and keys'''
                T_send, T_recv, N_send, N_recv = finalize_transport_keys(result['chain_key'])
                self.send_key = T_send
                self.recv_key = T_recv
                self.receiver_index=result['server_index']
                self.handshake_hash=result['handshake_hash']
                self.N_send = N_send
                self.N_recv = N_recv

                '''Construct connect message using the message builder for modularity.'''
                payload_dict = self.builder.CONNECT_request()
                '''Encode the data into bytes'''
                payload = msgpack.packb(payload_dict, use_bin_type = True)
                '''Use the encoded data and Wireguard states to create connect message.'''
                transport_msg, N_send = create_transport_message(
                    T_I_send = T_send,
                    N_I_send= N_send,
                    receiver_index=result['server_index'],
                    payload = payload
                )
                '''Use the send method to send connect message'''
                self.send(transport_msg)

        else:
            '''Returns a dictionary'''
            connect_msg = self.builder.CONNECT_request()
            self.send(connect_msg)

    def datagram_received(self, data, addr):
        '''
        The method is called automatically by the asyncrio.Datagram protocol whenever
        a datagram is recieved from the server. It is a synchronous method. It runs 
        on the event loops I/O thread. 
        '''
        if self.encrypted:
            '''Decrypes data and processes the message using the ResponseHandler class.'''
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
        '''Sends a messsage to the server. Also a synchronous method.'''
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
    '''Send a ping to the server to keep session alive.'''
    while True:
        await asyncio.sleep(30)
        if protocol.builder.session:
            protocol.send(protocol.builder.PING_request())
