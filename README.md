# Encrypted UDP Chat Client – Honours Project 2025

## Description
This project implements a secure, UDP-based chat client built for the CSC4026Z Honours course at the University of Cape Town. It supports both **cleartext** and **encrypted** communication over the network, incorporating WireGuard-inspired handshake and transport mechanisms.

The client communicates with a central server using a **custom wireguard protocol** over UDP. It allows users to:
- Set usernames.
- Join and create channels.
- Send direct and group messages.
- Inspect user and channel metadata.
- Maintain encrypted sessions over a lightweight transport layer.
- Handle user interaction and server responses asynchronously.

## Architecture
Each major directory has a distinct responsibility:

- `Encryption/`: Handles secure handshake and message encryption using simplified WireGuard logic.
- `messages/`: Provides logic for outbound message formatting and inbound response handling.
- `protocol/`: Manages encoding and decoding of messages using MsgPack serialization.
- `UI.py`: Implements the graphical interface using the Flet framework.
- `ChatClientProtocol.py`: Coordinates network communication and session management over UDP.

CSC4026Z_CHATSERVER_CWW/
│
├── ChatClientProtocol.py # Main client protocol handling UDP and encryption
├── UI.py # Flet-based GUI interface for the chat client
├── README.md # Project documentation
│
├── Encryption/ # WireGuard-inspired encryption protocol
│ ├── Encryption.py # Handles handshake, encryption, decryption, key derivation
│ 
│
├── messages/ # Message construction and response parsing
│ ├── MessageBuilder.py # Generates request dictionaries for all client operations
│ └── ResponseHandler.py # Parses and routes incoming server responses
│
├── protocol/ # Encoding/decoding utilities for transport
│ └── Codec.py # Encodes (MsgPack) and decodes messages

## 🧩 Core Components

### 1. ChatClientProtocol

#### Purpose:
Handles all network-level communication between the client and the server using `asyncio.DatagramProtocol`. It supports both encrypted and unencrypted message sending and receiving.

#### Key Responsibilities:
- **Establish connection** with the server and optionally perform a WireGuard-like handshake.
- **Encrypt and decrypt** messages using symmetric session keys after the handshake.
- **Send messages** to the server using the `send()` method, which automatically encrypts messages when required.
- **Receive datagrams** using `datagram_received()` and dispatch them to the `ResponseHandler`.

#### Notable Attributes:
- `send_key` / `recv_key`: Keys used for symmetric encryption/decryption after handshake.
- `N_send` / `N_recv`: Nonces used in AEAD encryption to ensure message uniqueness.
- `ui_callback`: Callback function to propagate server responses to the GUI or CLI layer.
- `send()`: Converts messages to bytes and encrypts if necessary before sending over the network.

### 2. MessageBuilder

#### Purpose:
Generates all valid client request messages as Python dictionaries, with automatic request handle generation and optional session binding.

#### Key Responsibilities:
- Build protocol-compliant requests for all operations, including:
  - `CONNECT`, `DISCONNECT`, `PING`
  - Channel management (`CREATE`, `JOIN`, `INFO`, etc.)
  - User interactions (`SET_USERNAME`, `USER_LIST`, `USER_MESSAGE`, `WHOIS`)
- Each request includes a randomly generated `request_handle` to uniquely identify it.
- Attaches the session ID to all requests once a session is established.

### 3. Response Handler

#### Purpose: 
Processes and interprets incoming messages from the server. Acts as a router that delegates responses to the appropriate handling function.

#### Key Responsibilities:
Key Responsibilities:
- Decode incoming byte or dictionary payloads.
- Route responses based on their response_type to specialized handler methods (e.g., handle_CHANNEL_JOIN_response()).
- Trigger UI updates through categorized callback channels such as:
    - channel_event, user_event, error, shutdown, etc.
- Manage session state, including user identity, session tokens, and shutdown routines.

### 4. Encryption
### Purpose:
Provides cryptographic primitives and helper functions necessary for establishing secure communication using a simplified WireGuard-like protocol. This module abstracts the details of Diffie-Hellman key exchange, symmetric authenticated encryption, hashing, and MAC calculations.

### Key Responsibilities:
- Generate key pairs for Diffie-Hellman using Curve25519.
- Compute shared secrets via scalar multiplication (DH).
- Encrypt and decrypt messages using AEAD ChaCha20-Poly1305.
- Compute secure hashes, HMACs, and key derivation functions.
- Construct MACs for message integrity validation.
- Generate and serialize timestamps for message freshness checking.
- Manage handshake hashing with incremental hash mixing (MixHash).

### Notable Functions:
- DH_Generate(): Generates a Curve25519 private/public key pair.
- DH(private, public): Computes a shared secret from a private and peer’s public key.
- AEAD_encrypt(key, nonce, plaintext, associated_data): Encrypts a message using AEAD ChaCha20-Poly1305.
- AEAD_decrypt(key, nonce, ciphertext, associated_data): Decrypts a message using AEAD ChaCha20-Poly1305.
- Hash(data): Computes the BLAKE2s hash of the input.
- Hmac(key, data): Computes a keyed-hash using BLAKE2s.
- Kdf1, Kdf2, Kdf3: Derives one, two, or three keys from a single input using HMAC-based KDF.
- Mac(key, data): Constructs a 16-byte message authentication code.
- Timestamp(): Returns a serialized current UNIX timestamp.
- MixHash(hash_val, data): Mixes data into a handshake hash using BLAKE2s.

### Notable Attributes:
Curve25519 and ChaCha20Poly1305 are used to maintain modern cryptographic standards.
Modular structure: Functions are stateless and reusable across different message types.
Usage: Imported and used within the ChatClientProtocol to support secure session establishment and transport-layer message protection.

### 5. UI

#### Purpose: 
The `UI.py` module implements the graphical interface using Flet

#### Key Features
- Modern multi-panel UI with navigation rail.
- Supports both cleartext and encrypted communication.
- Dynamic views for:
  - Username and identity management.
  - Viewing active users and querying WHOIS metadata.
  - Joining, creating, and interacting in channels.
  - Sending and receiving private direct messages (DMs).
  - Monitoring server events and ping activity.

#### Core UI Components
- `my_username_panel`: Displays identity and session info.
- `users_panel`: Lists active users and allows WHOIS queries.
- `channels_panel`: Enables creation, joining, and chatting in channels.
- `dm_panel`: Manages private messaging and conversation tabs.
- `server_activity_panel`: Logs server messages and pings in real-time.

#### Callback Architecture
The UI is powered by a dictionary of categorized callback functions passed to the `ResponseHandler`. These include:
- `channel_event`: Appends messages and channel updates.
- `user_event`: Handles DM reception and user-related info.
- `self_event`: Appends username related information.
- `user_list`: Populates dropdowns with active users.
- `channel_list`: Populates dropdowns with active channels.
- `error`, `status`, `welcome`, `shutdown`: Display appropriate messages to the user.
- `ok_acknowledged`: Marks DMs as successfully delivered.
- `server_log`: Logs ping and server-side messages to the activity panel.

UI logic is run in an async-compatible loop that communicates with the backend via `ChatClientProtocol`, allowing real-time updates without blocking the interface.

## How to Run

### Prerequisites
- Python 3.10 or higher
- Install dependencies:
```pip install flet msgpack cryptography pynacl ```

### To run the Flet-based graphical interface: 
```python UI.py```

### For debugging without the UI use:
```python ChatClientProtocol.py```

## Authors and acknowledgment
Nicolas Wise - WSXNIC001
Kerry Whyte - WHYKER001
Claire Campbell - CMPCLA004

