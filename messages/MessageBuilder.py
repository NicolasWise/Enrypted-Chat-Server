import random

class MessageBuilder:
    def __init__(self):
        self.session = None

    def setSession(self, session_id):
        self.session = session_id

    def CONNECT_request(self):
        return {
            'request_type':1,
            'request_handle': random.randint(0, 2**32-1)
        }