'''
Nicolas Wise
University of Cape Town
Computer Science, Honours, 2025

Class responsible for the encoding and decoding of data.
'''
import msgpack

class Codec:
    '''Decoded -> bytes
        Encoded -> Dict'''
    @staticmethod
    def encode(message_dict: dict) -> bytes:
        try:
            return msgpack.packb(message_dict)
        except Exception as e:
            print("Encoding error", e)

    @staticmethod
    def decode(message_bytes: bytes) -> dict:
        try:
            return msgpack.unpackb(message_bytes)
        except Exception as e:
            print('Decoding error', e)
            return {}