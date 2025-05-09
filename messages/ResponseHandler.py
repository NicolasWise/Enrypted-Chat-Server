from protocol.Codec import Codec

class ResponseHandler:
    def __init__(self):
        self.session = None
        self.username = None
        self.response_handlers = {
            22: self.handle_CONNECT_or_DISCONNECT,
            
        }

    def handle(self, data):
        decoded = Codec.decode(data)
        if not decoded:
            print('Received invalid message')
        
        response_type = decoded.get('response_type')
        handler = self.response_handlers.get(response_type)

        if handler:
            #call on the handler method whilst parsing it decoded data
            handler(decoded)
        else:
            print("Unhandled response type", response_type, decoded)


    #have to pass these methods decoded data
    def handle_CONNECT_or_DISCONNECT(self, data):
        self.session = data['session']
        self.username = data.get('username',self.username)
        print("Connected Session: ", self.session, " Username: ", self.username)
        print(data.get('message'))
