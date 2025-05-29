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

## Authors and acknowledgment
Nicolas Wise - WSXNIC001
Kerry Whyte
Claire Campbell

