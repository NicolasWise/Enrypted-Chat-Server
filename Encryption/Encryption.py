import os
import base64
import nacl.bindings
from decimal import Decimal, getcontext
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
import hashlib
import hmac
import struct
import time
import nacl.public
import math
import socket
import msgpack
import random

getcontext().prec = 30


# Functions

def DH(private_key, public_key):
    return nacl.bindings.crypto_scalarmult(n=private_key, p=public_key)

def DH_Generate():
    private_key = nacl.public.PrivateKey.generate()
    return (private_key._private_key, private_key.public_key._public_key) #public_key= private_key.public_key #return .encode() into bytes

def AEAD_encrypt(key: bytes, counter: int, plaintext: bytes, aad: bytes) -> bytes:
    cipher = ChaCha20Poly1305(key)
    #nonce = b"0" * 4 + int.to_bytes(counter, 8, "little")
    nonce = b'\x00' * 4 + counter.to_bytes(8, "little")
    return cipher.encrypt(nonce=nonce, data=plaintext, associated_data=aad)

def AEAD_decrypt(key: bytes, counter:int, ciphertext: bytes, aad: bytes) -> bytes:
    cipher = ChaCha20Poly1305(key)
    #nonce = b"0" * 4 + int.to_bytes(counter, 8, "little")
    nonce = b'\x00' * 4 + counter.to_bytes(8, "little")
    return cipher.decrypt(nonce=nonce, data=ciphertext, associated_data=aad)

def Hash(data: bytes) -> bytes:
    return hashlib.blake2s(data, digest_size=32).digest()

def Hmac(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, data, hashlib.blake2s).digest()

def Mac(key: bytes, data: bytes) -> bytes:
    return hashlib.blake2s(data, key=key, digest_size=16).digest()

def Kdfn(key: bytes, input: bytes, n: int) -> tuple[bytes, ...]:
    t0 = Hmac(key, input)
    outputs = []
    prev = b''
    for i in range(1, n + 1):
        data = prev + bytes([i]) if i > 1 else b'\x01'
        out = Hmac(t0, data)
        outputs.append(out)
        prev = out
    return tuple(outputs)

def Kdf1(key: bytes, input: bytes) -> bytes:
    return Kdfn(key, input, 1)[0]

def Kdf2(key: bytes, input: bytes) -> tuple[bytes, bytes]:
    return Kdfn(key, input, 2)

def Kdf3(key: bytes, input: bytes) -> tuple[bytes, bytes, bytes]:
    return Kdfn(key, input, 3)
    
def Timestamp(unix_time=None):
        # obtain unix time
        if unix_time is None:
            utc_time = time.time()
        else:
            utc_time = unix_time
        
        
        # set constants
        LEAP_SECONDS_OFFSET = 10  # matches the expected output
        TAI64_EPOCH_OFFSET = (1 << 62)
        
        # Calculate TAI64 label
        tai_seconds = math.floor(utc_time + LEAP_SECONDS_OFFSET)
        tai64_label = TAI64_EPOCH_OFFSET + tai_seconds
        # Calculate nanoseconds
        fractional_part = utc_time - math.floor(utc_time)
        nanoseconds = int(fractional_part * 1e6)  # Use microseconds 
        
        try:
            # Pack: big-endian unsigned long 9(8 bytes) and an unsigned int (4 bytes)
            result = struct.pack('>QI', tai64_label, nanoseconds)
            return result
        except struct.error as e:
            print(f"Error packing TAI64N timestamp: {e}")
            return None
# Handshake Initiation Message
def create_initiation_message():
    # print("=== Initiation Message Construction ===")

    # static keys
    client_private_key_b64 = "MLD+2orAWmuJ7Yf9dNVxRoYiV5etERP/B5kxW0SZEwk="
    server_public_key_b64 = "ZixewENi85M3vxEUIu0TC5/nrzuUsHAT4ZTdhc8BC0M=" 

    client_private_key = base64.b64decode(client_private_key_b64)
    client_public_key = nacl.bindings.crypto_scalarmult_base(client_private_key)
    server_public_key = base64.b64decode(server_public_key_b64)

    # protocol constants
    construction = b"Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s"
    identifier = b"WireGuard v1 zx2c4 Jason@zx2c4.com"

    # intitial chain key (c0)
    chain_key = Hash(construction)
    # print("chain_key:", chain_key)

    # hash = Hash(chain_key || Identifier)
    handshake_hash = Hash(chain_key + identifier)
    # print("handshake_hash_1:", handshake_hash)

    # hash = Hash(hash || S_R_pub)
    handshake_hash = Hash(handshake_hash + server_public_key)
    # print("handshake_hash_2:", handshake_hash)

    # Ephemeral keypair (E_I_priv, E_I_pub) = DH-Generate()
    ephemeral_private, ephemeral_public = DH_Generate()
    # print("ephemeral_private:", ephemeral_private)
    # print("ephemeral_public:", ephemeral_public)

    # chain_key = Kdf1(chain_key, E_I_pub)
    chain_key = Kdf1(chain_key, ephemeral_public)
    # print("chain_key after KDF1:", chain_key)

    # hash = Hash(hash || E_I_pub)
    handshake_hash = Hash(handshake_hash + ephemeral_public)
    # print("handshake_hash_3:", handshake_hash)

    shared_secret1 = DH(ephemeral_private, server_public_key)
    # print("shared_secret1:", shared_secret1)
    
    # (chain_key, key1) = Kdf2(chain_key, DH(E_I_priv, S_R_pub))
    chain_key, key1 = Kdf2(chain_key, shared_secret1)
    # print("chain_key after DH1:", chain_key)
    # print("key1:", key1)

    # AEAD encryption
    msg_static = AEAD_encrypt(
        key=key1,
        counter=0,
        plaintext=client_public_key,
        aad=handshake_hash
    )
    # print("msg_static:", msg_static)

    # hash = Hash(hash || msg_static)
    handshake_hash = Hash(handshake_hash + msg_static)
    # print("handshake_hash_4:", handshake_hash)

    # DH(client_static, server_static)
    shared_secret2 = DH(client_private_key, server_public_key)
    # print("shared_secret2:", shared_secret2)

    # (chain_key, key2) = Kdf2(chain_key, DH(S_I_priv, S_R_pub))
    chain_key, key2 = Kdf2(chain_key, shared_secret2)
    # print("chain_key after DH2:", chain_key)
    # print("key2:", key2)

    # AEAD encrypt timestamp 
    timestamp_bytes = Timestamp()
    # print("timestamp:", timestamp_bytes)

    msg_timestamp = AEAD_encrypt(key2, 0, timestamp_bytes, handshake_hash)
    # print("msg_timestamp:", msg_timestamp)

    # hash = Hash(hash || msg_timestamp)
    handshake_hash = Hash(handshake_hash + msg_timestamp)
    # print("handshake_hash_5:", handshake_hash)

    # Build message core 
    sender_index = os.urandom(4) # randomly set sender index
    # print("sender_index:", sender_index)

    message_core = (
        b'\x01' +                  # Message type
        b'\x00\x00\x00' +          # Reserved
        sender_index +
        ephemeral_public +
        msg_static +
        msg_timestamp
    )
    # print("message_core:", message_core)
    # print("message_core length:", len(message_core))

    # compute MAC1
    mac1 = compute_mac1(server_public_key, message_core)
    # print("mac1:", mac1)
    mac2 = b'\x00'*16 # mac 2 set to 0's

    # add MAC1, MAC2 to core message
    final_msg = message_core + mac1 + mac2
    # print("Final initiation message:", final_msg)

    return final_msg, ephemeral_private, client_private_key, chain_key, handshake_hash # what do we return here?

# connecting to the server - INITIATION REQUEST
def send_initiation_to_server(initiation_message: bytes):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(30)
    SERVER_ADDR = ("csc4026z.link", 51820)

    try:
        print("Sending initiation message...")
        sock.sendto(initiation_message, SERVER_ADDR)

        print(" Waiting for response...")
        response, addr = sock.recvfrom(1024) #why 1024?
        print("Received response from", addr)
        return response

    except socket.timeout:
        print(" No response — check message formatting or MAC1.")
        return None
    finally:
        sock.close()

# MAC1 = MAC(Hash("mac1----" || server_public_key), message_core)
def compute_mac1(server_public_key: bytes, message_core: bytes) -> bytes:
    
    label = b"mac1----"
    # Compute MAC key using BLAKE2s
    mac1_key = hashlib.blake2s(label + server_public_key, digest_size=32).digest()

    # Compute  MAC1 using BLAKE2s keyed MAC (digest_size=16)
    mac1 = hashlib.blake2s(message_core, key=mac1_key, digest_size=16).digest()
    return mac1

# consume responder message from server - INITIATION RESPONSE
def consume_responder_message(response_bytes, E_I_priv, client_private_key, chain_key, handshake_hash):
   
    assert response_bytes[0] == 0x02  # Ensure message type is correct

    server_index = response_bytes[4:8]               # Sender Index (can be stored)
    E_R_pub = response_bytes[12:44]                  # 32 bytes
    encrypted_empty = response_bytes[44:60]          # Encrypted empty message (16 bytes)
    mac1 = response_bytes[60:76]                     # Last 16 bytes

    # print("E_R_pub:", E_R_pub)
    # print("Encrypted empty:", encrypted_empty)
    # print("MAC1:", mac1.hex())

    # Mix E_R_pub into chain key
    chain_key = Kdf1(chain_key, E_R_pub)
    # print("chain_key after E_R_pub:", chain_key.hex())

    # Mix E_R_pub into handshake hash
    handshake_hash = Hash(handshake_hash + E_R_pub)
    # print("handshake_hash after E_R_pub:", handshake_hash.hex())

    # DH(E_I_priv, E_R_pub)
    shared1 = DH(E_I_priv, E_R_pub)
    chain_key = Kdf1(chain_key, shared1)
    # print("chain_key after DH(E_I_priv, E_R_pub):", chain_key.hex())

    # DH(client_static_priv, E_R_pub)
    shared2 = DH(client_private_key, E_R_pub)
    chain_key = Kdf1(chain_key, shared2)
    # print("chain_key after DH(S_I_priv, E_R_pub):", chain_key.hex())

    # Derive (chain_key, tmp, key3)
    #chain_key, tmp, key3 = Kdf3(chain_key, b'')
    q =b'\x00'*32
    chain_key, tmp, key3 = Kdf3(chain_key, q)
    # print("tmp:", tmp)
    # print("key3:", key3)

    # Mix tmp into handshake hash
    handshake_hash = Hash(handshake_hash + tmp)
    # print("handshake_hash after tmp:", handshake_hash.hex())

    # AEAD decryption of empty payload
    try:
        decrypted = AEAD_decrypt(key3, 0, encrypted_empty, handshake_hash)
    
        # print("✅ Decrypted responder payload (should be empty):", decrypted)
        #finalize_transport_keys(decrypted)
    except Exception as e:
        print("❌ Decryption failed:", e)
        return None

    # Final handshake hash = Hash(handshake_hash || msg_empty)
    handshake_hash = Hash(handshake_hash + decrypted)
    # print("✅ Updated handshake_hash:", handshake_hash)

    #finalize_transport_keys(chain_key)

    return {
        "chain_key": chain_key,
        "handshake_hash": handshake_hash,
        "key3": key3,
        "server_index": server_index
    }

# Derives transport keys and resets counters. Should be called after responder message is processed.
def finalize_transport_keys(chain_key: bytes):
    
    # print(chain_key)
    T_send, T_recv = Kdf2(chain_key, b'')
     # Also simulates memory zeroing for sensitive handshake material.
    N_send = 0
    N_recv = 0

    # print("=== Transport Keys Finalized ===")
    # print("T_send:", T_send)
    # print("T_recv:", T_recv)
    # print("N_send:", N_send)
    # print("N_recv:", N_recv)

    # Return keys and counters for transport phase
    return T_send, T_recv, N_send, N_recv    

# send transport message to server 
def send_transport_message(transport_msg: bytes):
    SERVER_ADDR = ("csc4026z.link", 51820)  # Same server as before
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.settimeout(30)
            sock.sendto(transport_msg, SERVER_ADDR)
            # print("✅ Transport message sent!")
        except Exception as e:
            print("❌ Failed to send transport message:", e)

# create transport message to be sent 
def create_transport_message(T_I_send: bytes, N_I_send: int, receiver_index: bytes, payload: bytes) -> tuple[bytes, int]:
    # Pad payload P to nearest 16-byte boundary 
    # padding_len = (16 - (len(payload) % 16)) % 16
    #padded_payload = payload + b'\x00' * padding_len
    padded_payload = payload # padded (don't just append 0's as above)

    # Encrypt payload
    encrypted_packet = AEAD_encrypt(
        key=T_I_send,
        counter=N_I_send,
        plaintext=padded_payload,
        aad=b''  # empty associated data
    )

    # Construct transport message
    msg_type = b'\x04'                   # 0x04 for transport
    reserved = b'\x00\x00\x00'           # 3 bytes zero
    counter_bytes = N_I_send.to_bytes(8, 'little')  # 8-byte little endian

    message = (
        msg_type +
        reserved +
        receiver_index +
        counter_bytes +
        encrypted_packet
    )

    # Increment counter
    return message, N_I_send + 1

# decrypts wireguard transport message - TRANSPORT message CONSUMPTION
def consume_transport_message(message: bytes, T_I_recv: bytes, N_I_recv: int, hash: bytes):
    '''
    Args:
        message (bytes): Full message received from the peer.
        T_I_recv (bytes): Receiver's transport key (derived via Kdf2).
        N_I_recv (int): Current receive counter.
        hash (bytes): The hash used as associated data (𝛜).
    
    Returns:
        tuple: (plaintext: bytes, counter: int) or None if decryption fails.
    """ '''
    try:
        msg_type = message[0]
        receiver_index = message[4:8]
        msg_counter = int.from_bytes(message[8:16], "little")
        encrypted_data = message[16:]

        # print("Trying decryption with:")
        # print("  Counter:", msg_counter)
        # print("  Ciphertext:", encrypted_data)
        # print("  Key:", T_I_recv)
        
        plaintext = AEAD_decrypt(T_I_recv, msg_counter, encrypted_data, aad=b'')
        # print("🔓 Decrypting transport message...")
        # print("Receiver Index:", receiver_index)
        # print("Message Counter:", msg_counter)

        # AEAD decrypt with transport receive key
        plaintext = AEAD_decrypt(
            key=T_I_recv,
            counter=msg_counter,
            ciphertext=encrypted_data,
            aad=b''
        )

        try:
            unpacked = msgpack.unpackb(plaintext, strict_map_key=False)
            print("✅ Decoded MessagePack:", unpacked)
        except Exception as e:
            print("❌ Failed to unpack message:", e)
            print("🔍 Raw plaintext:", plaintext)
        return plaintext, msg_counter + 1  # return updated receive counter

    except Exception as e:
        print("❌ Failed to consume transport message:", e)
        return None

def main():
  print("--- Building initiation message ---")
  msg, ephemeral_private, client_private_key, chain_key, handshake_hash = create_initiation_message() # create initiation message 

  print("\n--- Sending message to server ---")
  response = send_initiation_to_server(msg) # send initiation message

  if response:
    print("✅ Response received from server!")
    print("Response:", response) 

    # Optionally, consume responder message 
    result = consume_responder_message(response, ephemeral_private, client_private_key, chain_key, handshake_hash) # consume response from server
    if result:
        print("✅ Responder message successfully consumed!")
        # finalize transport keys AFTER successful handshake
        T_send, T_recv, N_send, N_recv = finalize_transport_keys(result['chain_key'])
           
       
        # format payload using dictionary
        request_handle = random.randint(0, 2**32 - 1)  # set request_handle to random int
        payload_dict = {
            "request_type": 1,
            "request_handle": request_handle
        }
        payload = msgpack.packb(payload_dict, use_bin_type=True)

        # construct the transport message back
        transport_msg, N_send = create_transport_message(
            T_I_send=T_send,
            N_I_send=N_send,
            receiver_index=result["server_index"],
            payload=payload
        )

        print("🚚 Transport message ready to sent:", transport_msg)
        # send transport message over UDP
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        SERVER_ADDR = ("csc4026z.link", 51820)
        try:
            sock.sendto(transport_msg, SERVER_ADDR)
            print("📤 Transport message sent")

            # Wait to receive a transport message back (for testing)
            sock.settimeout(30) # we can adjust this to be shorter/longer
            echoed_response, addr = sock.recvfrom(1024)
            print("📥 Echoed response received from", addr)

            # Consume the received back transport message 
            consume_result = consume_transport_message(
                message=echoed_response,
                T_I_recv=T_recv,
                N_I_recv=N_recv,
                hash=result["handshake_hash"]
            )
            # if result transport message sent back 
            if consume_result:
                plaintext, N_recv_updated = consume_result
                print("✅ Received decrypted payload:", plaintext)
            else:
                print("❌ Failed to decrypt the transport response.")

        # if socket times out
        except socket.timeout:
            print("❌ No transport message received (timeout).")
        # close the socket
        finally:
            sock.close()

    else:
        print("❌ Failed to consume responder message.") # failed to consume responder message
  else:
    print("❌ No response — check message formatting or MAC1.") # no response sent back

if __name__ == "__main__":
    main()

