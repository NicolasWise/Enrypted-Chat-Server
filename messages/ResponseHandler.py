class ResponseHandler:
    def __init__(self):
        self.session = None
        self.username = None
        self.response_handlers = {
            22: self.handle_CONNECT_or_DISCONNECT,
        }

    #have to pass these methods decoded data
    def handle_CONNECT_or_DISCONNECT(self, data):
        self.session = data['session']
        self.username = data.get('username',self.username)
        print("Connected Session: ", self.session, " Username: ", self.username)
        print(data.get('message'))
