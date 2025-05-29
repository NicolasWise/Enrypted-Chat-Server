import random
'''
Nicolas Wise
University of Cape Town
Computer Science, Honours, 2025

Class responsble for all possible messages from the client to the server.
'''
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
    
    def PING_request(self):
        return {
            'request_type':3,
            'session':self.session,
            'request_handle':random.randint(0, 2**32-1)
        }
    
    def DISCONNECT_request(self):
        return {
            'request_type':2,
            'session': self.session,
            'request_handle':random.randint(0, 2**32-1)
        }
    
    def CHANNEL_CREATE_request(self, channel_name, channel_desc):
        return{
            'request_type':4,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1),
            'channel': channel_name,
            'description': channel_desc
        }
    
    def CHANNEL_LIST_request(self, offset=0):
        return{
            'request_type':5,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1),
            'offset': offset
        }
    
    def CHANNEL_INFO_request(self, channel_name):
        return {
            'request_type': 6,
            'session': self.session,
            'request_handle': random.randint(0,2**32-1),
            'channel': channel_name
        }
    
    def CHANNEL_JOIN_request(self, channel_name):
        return {
            'request_type':7,
            'session': self.session,
            'request_handle': random.randint(0,2**32-1),
            'channel': channel_name
        }
    
    def CHANNEL_LEFT_request(self, channel_name):
        return{
            'request_type': 8,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1),
            'channel': channel_name
        }
    
    def CHANNEL_MESSAGE_request(self, channel_name, channel_message):
        return{
            'request_type': 9,
            'session': self.session,
            'request_handle': random.randint(0,2**32-1),
            'channel': channel_name,
            'message': channel_message
        }
    
    def SET_USERNAME_request(self, username):
        return{
            'request_type': 13,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1),
            'username': username
        }
    
    def USER_LIST_request(self, channel_name=None, offset=0):
        req = {
            'request_type': 14,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1),
            'offset': offset
        }
        # Channel name is optional
        if channel_name is not None:
            req['channel'] = channel_name
        return req
    
    def USER_MESSAGE_request(self, to_username, message):
        return {
            'request_type': 12,
            'session': self.session,
            'request_handle': random.randint(0,2**32-1),
            'to_username': to_username,
            'message': message
        }
    
    def CHANNEL_INFO_WHOAMI_request(self):
        return{
            'request_type': 11,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1)
        }
    
    def WHOIS_request(self, username):
        return {
            'request_type': 10,
            'session': self.session,
            'request_handle': random.randint(0, 2**32-1),
            'username': username
        }
    
