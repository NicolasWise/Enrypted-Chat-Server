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

getcontext().prec = 30

# === Crypto Primitives ===

def DH(private_key, public_key):
    return nacl.bindings.crypto_scalarmult(n=private_key, p=public_key)

def DH_Generate():
    private_key = nacl.public.PrivateKey.generate()
    return (private_key._private_key, private_key.public_key._public_key)



def AEAD_encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes) -> bytes:
    cipher = ChaCha20Poly1305(key)
    return cipher.encrypt(nonce=nonce, data=plaintext, associated_data=aad)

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
            # Get Unix time
        if unix_time is None:
            utc_time = time.time()
        else:
            utc_time = unix_time
        
        
        # Constants
        LEAP_SECONDS_OFFSET = 10  # This matches the expected output
        TAI64_EPOCH_OFFSET = (1 << 62)
        
        # Calculate TAI64 label
        tai_seconds = math.floor(utc_time + LEAP_SECONDS_OFFSET)
        tai64_label = TAI64_EPOCH_OFFSET + tai_seconds
        
        # Calculate nanoseconds
        fractional_part = utc_time - math.floor(utc_time)
        nanoseconds = int(fractional_part * 1e6)  # Use microseconds precision
        
        try:
            # Pack as big-endian 8-byte unsigned long and 4-byte unsigned int
            result = struct.pack('>QI', tai64_label, nanoseconds)
            return result
        except struct.error as e:
            print(f"Error packing TAI64N timestamp: {e}")
            return None
# === Handshake Initiation Message ===
def create_initiation_message():
    # --- [STATIC KEYS] ---
    client_private_key_b64 = "XHC1H/Dza74AtnOzLNUcRmrvYs2tRYzUMxU/CkG1WkA="
    server_public_key_b64 = "ZixewENi85M3vxEUIu0TC5/nrzuUsHAT4ZTdhc8BC0M="

    client_private_key = base64.b64decode(client_private_key_b64)
    client_public_key = nacl.bindings.crypto_scalarmult_base(client_private_key)
    server_public_key = base64.b64decode(server_public_key_b64)

    # --- [CONSTANTS] ---
    CONSTRUCTION = b"Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s"
    IDENTIFIER = b"WireGuard v1 zx2c4 Jason@zx2c4.com"

    # Step 1: chain_key = Hash(CONSTRUCTION)
    chain_key = Hash(CONSTRUCTION)

    # Step 2: hash = Hash(chain_key || IDENTIFIER)
    handshake_hash = Hash(chain_key + IDENTIFIER)

    # Step 3: hash = Hash(hash || S_R_pub)
    handshake_hash = Hash(handshake_hash + server_public_key)

    # Step 4: ephemeral keypair
    ephemeral_private, ephemeral_public = DH_Generate()

    # Step 5: chain_key = Kdf1(chain_key, ephemeral_public)
    chain_key = Kdf1(chain_key, ephemeral_public)

    # Step 6: hash = Hash(hash || ephemeral_public)
    handshake_hash = Hash(handshake_hash + ephemeral_public)

    # Step 7: DH(ephemeral_private, server_static_pub)
    shared_secret1 = DH(ephemeral_private, server_public_key)
    chain_key, key1 = Kdf2(chain_key, shared_secret1)

    # Step 8: AEAD_encrypt(key1, 0, client_static_pub, hash)
    msg_static = AEAD_encrypt(
        key1,
        nonce=b'\x00' * 12,
        plaintext=client_public_key,
        aad=handshake_hash
    )
    handshake_hash = Hash(handshake_hash + msg_static)

    # Step 9: DH(client_private, server_static_pub)
    shared_secret2 = DH(client_private_key, server_public_key)
    chain_key, key2 = Kdf2(chain_key, shared_secret2)

    # Step 10: AEAD_encrypt(key2, 0, timestamp, hash)
    msg_timestamp = AEAD_encrypt(
        key2,
        nonce=b'\x00' * 12,
        plaintext=Timestamp(),
        aad=handshake_hash
    )
    handshake_hash = Hash(handshake_hash + msg_timestamp)


import socket

def send_initiation_to_server():
    message = create_initiation_message()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)

    SERVER_ADDR = ("csc4026z.link", 51820)  # Example port, check assignment for actual port

    try:
        print("Sending initiation message...")
        sock.sendto(message, SERVER_ADDR)

        print("Waiting for response...")
        response, addr = sock.recvfrom(1024)
        print("Received response from", addr)
        print("Hex dump:", response.hex())

        return response

    except socket.timeout:
        print("No response — possible error in message formatting or MAC1.")
    finally:
        sock.close()

def compute_mac1(server_public_key: bytes, message_core: bytes) -> bytes:
    """
    Computes MAC1 using the WireGuard spec:
        MAC1 = MAC(Hash("mac1----" || server_public_key), message_core)

    This version is styled to match your current method naming and layout.
    """
    # Step 1: Use the correct UTF-8 label "mac1----" (8 bytes)
    label = b"mac1----"

    # Step 2: Compute the MAC key using BLAKE2s
    mac1_key = hashlib.blake2s(label + server_public_key, digest_size=32).digest()

    # Step 3: Compute the actual MAC1 using BLAKE2s keyed MAC (digest_size=16)
    mac1 = hashlib.blake2s(message_core, key=mac1_key, digest_size=16).digest()

    return mac1

def create_test_initiation_message():
    # === Static keys from worked example ===
    #client_private_key = bytes.fromhex("9978936550ddb768d5644ac7a57e83bd58044de23915e2f1e8d856466b30f8a1")
    #server_public_key = bytes.fromhex("662c5ec04362f39337bf114222ed130b9fe7af3b94b0c013e194dd85cf010b43") # wrong
    client_private_key = b'\x99x\x93eP\xdd\xb7h\xd5dJ\xc7\xa5~\x83\xbdX\x04M\xe29\x15\xe2\xf1\xe8\xd8VFk0\xf8\xa1'
    server_public_key = b'f,^\xc0Cb\xf3\x937\xbf\x11\x14"\xed\x13\x0b\x9f\xe7\xaf;\x94\xb0p\x13\xe1\x94\xdd\x85\xcf\x01\x0bC'
    
    # === Fixed ephemeral keys from paper ===
    ephemeral_private = bytes.fromhex("ac03186230c4f7d42aa72d8126fbc7b3504730aea4793090e2e4e2a0675c83b6")
    ephemeral_public  = bytes.fromhex("b113b4d30052278b80d1ccc8581b59662834ce26d056de97ffba3224759be347") # correct

    # === Fixed timestamp ===
    fixed_timestamp = Timestamp(1744377020.21733)  # This is a placeholder; replace with the correct one

    # Continue with protocol steps...
    # Step 1: Initial chain key and handshake hash
    construction = b"Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s"
    identifier = b"WireGuard v1 zx2c4 Jason@zx2c4.com"

    chain_key = Hash(construction)
    print("chain_key:", chain_key)  # Should match the paper

    handshake_hash = Hash(chain_key + identifier)
    print("handshake_hash_1:", handshake_hash)

    handshake_hash = Hash(handshake_hash + server_public_key)
    print("handshake_hash_2:", handshake_hash)

    chain_key = Kdf1(chain_key, ephemeral_public)
    print("chain_key after KDF1:", chain_key)

    handshake_hash = Hash(handshake_hash + ephemeral_public)
    print("handshake_hash_3:", handshake_hash)

    # Step 5: DH(ephemeral_private, server_static_pub)
    shared_secret1 = DH(ephemeral_private, server_public_key)
    chain_key, key1 = Kdf2(chain_key, shared_secret1)
    print("shared_secret1:", shared_secret1)
    print("chain_key after DH1:", chain_key)
    print("key1:", key1)

    # Step 6: AEAD encrypt client static pub key
    client_public_key = nacl.bindings.crypto_scalarmult_base(client_private_key)
    msg_static = AEAD_encrypt(key1, b'\x00'*12, client_public_key, handshake_hash)
    print("msg_static:")

    handshake_hash = Hash(handshake_hash + msg_static)
    print("handshake_hash_4:",handshake_hash)

    # Step 7: DH(client_private, server_public)
    shared_secret2 = DH(client_private_key, server_public_key)
    chain_key, key2 = Kdf2(chain_key, shared_secret2)
    print("shared_secret2:", shared_secret2)
    print("chain_key after DH2:", chain_key)
    print("key2:", key2)

    # Step 8: Encrypt timestamp
    # Use real fixed timestamp from paper: 1744377020.21733
    t = 1744377020.21733
    timestamp_bytes = Timestamp(t)
    msg_timestamp = AEAD_encrypt(key2, b'\x00'*12, timestamp_bytes, handshake_hash)
    print("msg_timestamp:", msg_timestamp)

    handshake_hash = Hash(handshake_hash + msg_timestamp)
    print("handshake_hash_5:", handshake_hash)

    # Step 9: Build final message
    sender_index = bytes.fromhex("5a0d85ee")
    message_core = (
        b'\x01' + b'\x00\x00\x00' +
        sender_index +
        ephemeral_public +
        msg_static +
        msg_timestamp
    )

    print("core: ", message_core) # correct
    print("message_core length:", len(message_core)) # correct
   # Step 12: MAC1 (only, no mac2 as per brief)
    label_mac1 = b"mac1----"
     # Step 2: Compute the 32-byte hash key: Hash(label || server_pub)
    mac1_key = hashlib.blake2s(label_mac1 + server_public_key, digest_size=32).digest()
    # Step 3: Compute the MAC over the message_core using BLAKE2s with 16-byte output
    mac1 = hashlib.blake2s(message_core, key=mac1_key, digest_size=16).digest()
    # print("mac ", mac1_key)
    #mac1 = Mac(Hash("mac1----" || server_public_key), message_core)


    server_public_key = b'f,^\xc0Cb\xf3\x937\xbf\x11\x14"\xed\x13\x0b\x9f\xe7\xaf;\x94\xb0p\x13\xe1\x94\xdd\x85\xcf\x01\x0bC'
    mac1 = compute_mac1(server_public_key, message_core)
   
    print("mac1 == ", mac1)
    print("mac1 (hex) == ", mac1.hex())
    b'/\x1a\x0b\xedH\xbb\xe63\xe8?\xa2bvX\x84\xb3'

print(create_test_initiation_message())
# msg = create_initiation_message()

