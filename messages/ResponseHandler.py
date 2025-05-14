from protocol.Codec import Codec
'''Class responsible for all the possible responses from the server.'''
class ResponseHandler:
    def __init__(self):
        self.session = None
        self.latest_response = None
        self.username = None
        self.response_handlers = {
            22: self.handle_CONNECT_or_DISCONNECT,
            24: self.handle_PING_response,
            20: self.handle_ERROR_response,
            21: self.handle_OK_response,
            25: self.handle_CHANNEL_CREATE_response,
            26: self.handle_CHANNEL_LIST_response,
            27: self.handle_CHANNEL_INFO_response,
            28: self.handle_CHANNEL_JOIN_response,
            29: self.handle_CHANNEL_LEFT_response,
            30: self.handle_CHANNEL_MESSAGE_response,
            31: self.handle_WHOIS_response,
            32: self.handle_WHOAMI_response,
            33: self.handle_USER_MESSAGE_response,
            34: self.handle_SET_USERNAME_response,
            35: self.handle_USER_LIST_response,
            36: self.handle_SERVER_MESSAGE_response,
            37: self.handle_SERVER_SHUTDOWN_response,
        }

    def handle(self, data):
        '''Decodes data sent from the server'''
        decoded = Codec.decode(data)
        '''Error Checking'''
        if not decoded:
            print('Received invalid message')
            return
        
        self.latest_response = decoded  # Store the latest message here

        response_type = decoded.get('response_type')

        response_handle = decoded.get('response_handle')
        if response_handle is None:
            print("Unsolicited Message")
        '''Return the needed handler method for the given response type'''
        handler = self.response_handlers.get(response_type)

        if handler:
            '''call on the handler method whilst parsing it decoded data'''
            handler(decoded)
        else:
            print("Unhandled response type", response_type, decoded)


    def handle_CONNECT_or_DISCONNECT(self, data):
        self.session = data['session']
        self.username = data.get('username',self.username)
        print("Connected Session: ", self.session, " Username: ", self.username)
        print(data.get('message'))

    def handle_PING_response(self, data):
        self.session = data['session']
        print(f"PING acknowledged by server (session {self.session})")

    def handle_OK_response(self, data):
        print("OK: Server successfully processed request.")

    def handle_ERROR_response(self,data):
        print("Error from server:")
        print(data.get('error', 'No error message provided.'))

    def handle_SERVER_SHUTDOWN_response(self, data):
        print('Server is shutting down.')
        print(data.get('message'))
        self.session = None

    def handle_SERVER_MESSAGE_response(self, data):
        print(f"Server message: {data.get('message')}")

    def handle_CHANNEL_CREATE_response(self, data):
        print(f"Channel Created: {data.get('channel')} - {data.get('description')}")

    def handle_CHANNEL_LIST_response(self, data):
        print("Channel List:")
        for channel in data['channels']:
            print(f"{channel}")
        if data.get('next_page'):
            print("More channels available")

    def handle_CHANNEL_INFO_response(self, data):
        print(f"Channel Info {data['channel']} - {data['description']}")
        print("Members:", ', '.join(data['members']))

    def handle_CHANNEL_JOIN_response(self, data):
        print(f"JOIN {data.get('username', 'Unknown')} joined channel {data.get('channel', 'Unknown')}")

    def handle_CHANNEL_LEFT_response(self, data):
        print(f"LEAVE {data.get('username', 'Unknown')} left channel {data.get('channel', 'Unknown')}")

    def handle_CHANNEL_MESSAGE_response(self, data):
        print(f"{data['channel']} {data['username']} sent: {data['message']}")

    def handle_SET_USERNAME_response(self, data):
        print(f"Username Change {data['old_username']} to {data['new_username']}")

    def handle_USER_LIST_response(self, data):
        print("User List")
        for user in data['users']:
            print(f"{user}")
        if data.get('next_page'):
            print("More users available...")

    def handle_USER_MESSAGE_response(self, data):
        print(f"DM from {data['from_username']} {data['message']}")

    def handle_WHOAMI_response(self, data):
        print(f"WHOAMI You are: {data['username']}")

    def handle_WHOIS_response(self, data):
        print(f"WHOIS {data['username']} ({data['status']})")
        print("Channels:", ', '.join(data['channels']))
        print(f"Transport: {data['transport']}")
        if data['transport'] == 'wireguard':
            print(f"Wireguard Key: {data['wireguard_public_key']}")
    
