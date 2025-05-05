import msgpack

class Codec:
    def encode(message_dict: dict) -> bytes:
        try:
            return msgpack.pack(message_dict)
        except Exception as e:
            print("Encoding error", e)

    def decode(message_bytes: bytes) -> dict:
        try:
            return msgpack.unpack(message_bytes)
        except Exception as e:
            print('Decoding error', e)
            return {}