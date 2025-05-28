from protocol.Codec import Codec
import asyncio

'''Class responsible for all the possible responses from the server.'''
class ResponseHandler:

    def __init__(self, ui_callbacks=None):
        self.session = None
        self.latest_response = None
        self.username = None
        self.ui_callbacks = ui_callbacks or {} # for UI displays
        self.user_list_display_enabled = True 
        self.response_handlers = {
            22: self.handle_CONNECT_response,
            23: self.handle_DISCONNECT_response,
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

    def send_to_ui(self, category, message, broadcast=False):
        '''Generic method for displaying messages to all UIs'''
        print(f"[UI_CALLBACK] {category} -> {message}")
        if broadcast:
            for cb in self.ui_callbacks.values():
                cb(message)
        elif category in self.ui_callbacks:
            self.ui_callbacks[category](message)
        else:
            print(f"[{category.upper()}] {message}")

    def handle(self, data):
        '''Ensures data is decoded once and correctly handled'''
        if isinstance(data, dict):
            decoded = data
        else:
            try:
                decoded = Codec.decode(data)
            except Exception as e:
                print(f"Decoding error: {e}")
                return

        if not decoded:
            print('Received invalid message')
            return

        self.latest_response = decoded
        

        response_type = decoded.get('response_type')
        response_handle = decoded.get('response_handle')
        print(f"[DEBUG] Dispatching response_type {response_type} with data: {decoded}")

        handler = self.response_handlers.get(response_type)
        if handler:
            handler(decoded)
        else:
            print("Unhandled response type", response_type, decoded)
        # Decodes data sent from the server'''
        '''decoded = Codec.decode(data)
        # Error Checking
        if not decoded:
            print('Not decodec')
            return
        
        self.latest_response = decoded  # Store the latest message here

        response_type = decoded.get('response_type')

        response_handle = decoded.get('response_handle')
        if response_handle is None:
            print("Unsolicited Message")
        # Return the needed handler method for the given response type
        handler = self.response_handlers.get(response_type)

        if handler:
            # call on the handler method whilst parsing it decoded data
            handler(decoded)
        else:
            print("Unhandled response type", response_type, decoded)'''


    def handle_CONNECT_response(self, data):
        self.session = data['session']
        self.username = data.get('username', self.username)
        msg = data.get('message', '')

        # Extract number of users (optional)
        user_count = "unknown"
        if "currently" in msg:
            try:
                user_count = msg.split("currently")[1].split("users")[0].strip()
            except:
                pass

            if 'welcome' in self.ui_callbacks:
                self.ui_callbacks['welcome'](
                    f"Welcome! You are connected as {self.username}. {user_count} users online."
                )

            if 'status' in self.ui_callbacks:
                self.ui_callbacks['status'](
                    f"Connected | {user_count} users online"
                )
            
            async def delayed_initial_lists():
                await asyncio.sleep(0.1)
                if 'user_list' in self.ui_callbacks:
                    self.ui_callbacks['user_list']("AUTO_REQUEST")
                if 'channel_list' in self.ui_callbacks:
                    self.ui_callbacks['channel_list']("AUTO_REQUEST")
            asyncio.create_task(delayed_initial_lists())

            self.send_to_ui('self_event', f"Session {self.session} established.")
            self.username = data.get('username', self.username)
            if 'set_my_username' in self.ui_callbacks:
                self.ui_callbacks['set_my_username'](self.username)
        else:
            self.send_to_ui("error", msg)


        '''self.session = data['session']
        self.username = data.get('username', self.username)
        message = f"Connected (session: {self.session}) as {self.username}"
        self.send_to_ui('self_event', message)'''

        '''self.session = data['session']
        self.username = data.get('username',self.username)
        print("Connected Session: ", self.session, " Username: ", self.username)
        print(data.get('message'))'''

    def handle_DISCONNECT_response(self, data):
        message = data.get('message', 'Disconnected.')
        self.send_to_ui('shutdown', message)
        self.session = None

    def handle_PING_response(self, data):
        self.session = data['session']
        self.send_to_ui('server_log', f"PING acknowledged by server (session {self.session})")
        # self.send_to_ui('self_event', f"PING acknowledged by server (session {self.session})")
        '''self.session = data['session']
        print(f"PING acknowledged by server (session {self.session})")'''

    def handle_OK_response(self, data):
        if 'ok_acknowledged' in self.ui_callbacks:
            self.ui_callbacks['ok_acknowledged']()
            self.send_to_ui('self_event', "Server successfully processed request")
        else:
            self.send_to_ui('self_event', "Server successfully processed request")

        '''request = self.latest_response  # still stores the last message sent
        request_type = request.get("request_type")

        # Special case: you just sent a DM
        if request_type == 12:  # USER_MESSAGE
            self.send_to_ui('self_event', "Server successfully processed request.")'''


        '''request = self.latest_response  # still stores the last message sent
        request_type = request.get("request_type")

        # Special case: you just sent a DM
        if request_type == 12:  # USER_MESSAGE
            to_username = request.get("to_username")
            message = request.get("message")
            if to_username and message:
                formatted = f"🟣 You to {to_username}: {message}"
                self.send_to_ui("user_event", formatted)

        else:
            self.send_to_ui('self_event', "Server successfully processed request.")'''
        '''self.send_to_ui('self_event', "Server successfully processed request.")'''
        '''print("OK: Server successfully processed request.")'''

    def handle_ERROR_response(self,data):
        error_msg = data.get('error', 'No error message provided.')
        if error_msg == "Session not found":
            # Force shutdown
            self.send_to_ui('shutdown', error_msg)
        else:
            self.send_to_ui('error', error_msg)
        # self.send_to_ui('self_event', f"Error from server: {error_msg}", True)
        '''print("Error from server:")
        print(data.get('error', 'No error message provided.'))'''

    def handle_SERVER_SHUTDOWN_response(self, data):
        message = f"Server is shutting down: {data.get('message')}"
        if 'shutdown' in self.ui_callbacks:
            self.ui_callbacks['shutdown'](message)
            self.send_to_ui('server_log', message)
        else:
            self.send_to_ui('self_event', message)
        self.session = None
        ''''print('Server is shutting down.')
        print(data.get('message'))

        self.session = None'''

    def handle_SERVER_MESSAGE_response(self, data):
        message = f"Server message: {data.get('message')}"
        self.send_to_ui('server_log', message)
        # self.send_to_ui('self_event', message) # broadcasts to all UIs

        '''print(f"Server message: {data.get('message')}")'''
        # print(message)


    def handle_CHANNEL_CREATE_response(self, data):
        if not data.get('description'):
            message = f"You created channel {data.get('channel')}"
        else:
            message = f"You created channel {data.get('channel')} - {data.get('description')}"
        self.send_to_ui('channel_event', message)

        '''print(f"Channel Created: {data.get('channel')} - {data.get('description')}")

        message = f"Channel Created: {data.get('channel')} - {data.get('description')}"
        if 'channel' in self.ui_callbacks:
            self.ui_callbacks['channel'](message)'''

    def handle_CHANNEL_LIST_response(self, data):
        channels = "\n".join(data['channels'])
        if len(channels)==0:
            self.send_to_ui('channel_event', "There are currently no active channels, create one to start chatting!")
        else:
            message = f"Channel List:\n{channels}"
            self.send_to_ui('channel_event', message)

            # If more channels exist, trigger the UI to request next page
            if data.get('next_page'):
                self.send_to_ui('channel_event', "[TRIGGER_NEXT_CHANNEL_PAGE]")

        '''print("Channel List:")
        for channel in data['channels']:
            print(f"{channel}")
        if data.get('next_page'):
            print("More channels available")'''

    def handle_CHANNEL_INFO_response(self, data):
        message = (f"Channel Info: {data['channel']} - {data['description']}\n"
                   f"Members: {', '.join(data['members'])}")
        self.send_to_ui('channel_event', message)

        '''print(f"Channel Info {data['channel']} - {data['description']}")
        print("Members:", ', '.join(data['members']))'''

    def handle_CHANNEL_JOIN_response(self, data):
        message = f"{data.get('username', 'Unknown')} joined {data.get('channel', 'Unknown')}"
        self.send_to_ui('channel_event', message)

        '''print(f"JOIN {data.get('username', 'Unknown')} joined channel {data.get('channel', 'Unknown')}")'''

    def handle_CHANNEL_LEFT_response(self, data):
        message = f"{data.get('username', 'Unknown')} left {data.get('channel', 'Unknown')}"
        self.send_to_ui('channel_event', message)

        '''print(f"LEAVE {data.get('username', 'Unknown')} left channel {data.get('channel', 'Unknown')}")'''

    def handle_CHANNEL_MESSAGE_response(self, data):
        message = f"[{data['channel']}] {data['username']}: {data['message']}"
        self.send_to_ui('channel_event', message)
        '''print(f"{data['channel']} {data['username']} sent: {data['message']}")'''

    def handle_SET_USERNAME_response(self, data):
        self.username = data.get('new_username', self.username)
        if 'set_my_username' in self.ui_callbacks:
            self.ui_callbacks['set_my_username'](self.username)
        message = f"Username changed: {data['old_username']} ➝ {data['new_username']}"
        self.send_to_ui('self_event', message)

        '''print(f"Username Change {data['old_username']} to {data['new_username']}")'''

    def handle_USER_LIST_response(self, data):
        users = data.get("users", [])
        if "user_list" in self.ui_callbacks:
            self.ui_callbacks["user_list"](users)
        if data.get("next_page"):
            self.send_to_ui('user_event', "[TRIGGER_NEXT_USER_PAGE]")
        '''users = data.get("users", [])
        if "user_list" in self.ui_callbacks:
            print("[DEBUG] Calling user_list callback...")
            self.ui_callbacks["user_list"](users)
        
        if data.get('next_page'):
            self.send_to_ui('user_event', "[TRIGGER_NEXT_USER_PAGE]")'''


        '''print("Received users:", data['users'])
        users = "\n".join(data['users'])
        self.send_to_ui('user_event', f"User List:\n{users}")

        if data.get('next_page'):
            self.send_to_ui('user_event', "[TRIGGER_NEXT_USER_PAGE]")'''
        

        '''users = "\n".join(data['users'])
        message = f"👥 User List:\n{users}"
        if data.get('next_page'):
            message += "\n... more users available."
        self.send_to_ui('user_event', message)'''

        '''print("User List")
        for user in data['users']:
            print(f"{user}")
        if data.get('next_page'):
            print("More users available...")'''

    def handle_USER_MESSAGE_response(self, data):
        message = f"DM from {data['from_username']}: {data['message']}"
        self.send_to_ui('user_event', message)

        '''print(f"DM from {data['from_username']} {data['message']}")'''

    def handle_WHOAMI_response(self, data):
        message = f"🙋 You are: {data['username']}"
        self.send_to_ui('self_event', message)
        '''print(f"WHOAMI You are: {data['username']}")'''

    def handle_WHOIS_response(self, data):
        lines = [
            f"WHOIS: {data['username']} ({data['status']})",
            f"Channels: {', '.join(data['channels'])}",
            f"Transport: {data['transport']}",
        ]
        if data['transport'] == 'wireguard':
            lines.append(f"Wireguard Key: {data['wireguard_public_key']}")
        message = "\n".join(lines)
        self.send_to_ui('user_event', message)

        '''print(f"WHOIS {data['username']} ({data['status']})")
        print("Channels:", ', '.join(data['channels']))
        print(f"Transport: {data['transport']}")
        if data['transport'] == 'wireguard':
            print(f"Wireguard Key: {data['wireguard_public_key']}")'''
    
