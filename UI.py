import asyncio
import threading
import flet as ft

from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

class ChatClientProtocol(asyncio.DatagramProtocol):
    def __init__(self, ui_callback):
        self.transport = None
        self.builder = MessageBuilder()
        self.handler = ResponseHandler()
        self.server_address = ('csc4026z.link', 51825)
        self.ui_callback = ui_callback

    def connection_made(self, transport):
        self.transport = transport
        self.send(self.builder.CONNECT_request())

    def datagram_received(self, data, addr):
        self.handler.handle(data)
        if self.handler.session:
            self.builder.setSession(self.handler.session)

        # Push raw message to UI
        if self.ui_callback:
            self.ui_callback(self.handler.latest_response)

    def send(self, message):
        encoded = Codec.encode(message)
        self.transport.sendto(encoded)

async def ping_loop(protocol):
    while True:
        await asyncio.sleep(30)
        if protocol.builder.session:
            protocol.send(protocol.builder.PING_request())

def start_async_client(ui_callback, on_ready):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def start():
        transport, protocol = await loop.create_datagram_endpoint(
            lambda: ChatClientProtocol(ui_callback),
            remote_addr=('csc4026z.link', 51825)
        )
        on_ready(protocol)
        asyncio.create_task(ping_loop(protocol))

    loop.run_until_complete(start())
    loop.run_forever()

def flet_main(page: ft.Page):
    page.title = "Chat Client"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 10
    
    protocol = None  # Declare it in the enclosing scope

    # Create a ListView for the chat messages
    output_list = ft.ListView(
        expand=True,
        spacing=10,
        auto_scroll=True
    )
    
    # Put the ListView inside a Container with a fixed height
    output_container = ft.Container(
        content=output_list,
        height=400,
        border_radius=5,
        padding=10,
        expand=True
    )

    input_box = ft.TextField(label="Message", expand=True)
    send_button = ft.ElevatedButton(text="Send", disabled=True)

    username_field = ft.TextField(label="Username", prefix_text="", on_submit=lambda e: set_username())
    channel_name = ft.TextField(label="Channel name")
    channel_desc = ft.TextField(label="Channel description")

    controls = ft.Column([
        ft.Row([username_field]),
        ft.Row([channel_name, channel_desc]),
        ft.Row([
            ft.ElevatedButton("List Channels", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LIST_request())),
            ft.ElevatedButton("Create Channel", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_CREATE_request(channel_name.value, channel_desc.value))),
            ft.ElevatedButton("Join Channel", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_JOIN_request(channel_name.value))),
            ft.ElevatedButton("Leave Channel", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LEFT_request(channel_name.value))),
        ]),
        ft.Row([
            ft.ElevatedButton("List Users", on_click=lambda e: protocol.send(protocol.builder.USER_LIST_request(None))),
            ft.ElevatedButton("Whoami", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_INFO_WHOAMI_request())),
        ]),
        ft.Row([input_box, send_button]),
        output_container  # Use the container here instead of the TextField
    ])

    page.add(controls)

    def append_output(text):
        # Add a new Text control to the ListView
        output_list.controls.append(ft.Text(text, selectable=True))
        page.update()

    def set_username():
        name = username_field.value
        if name.startswith("clear-"):
            protocol.send(protocol.builder.SET_USERNAME_request(name))
        else:
            append_output("Username must start with 'clear-'")

    def send_message(e=None):
        msg = input_box.value
        if msg:
            protocol.send(protocol.builder.CHANNEL_MESSAGE_request(channel_name.value, msg))
            input_box.value = ""
            page.update()

    send_button.on_click = send_message
    input_box.on_submit = send_message

    def on_protocol_ready(proto):
        nonlocal protocol
        protocol = proto
        send_button.disabled = False
        page.update()

    def network_callback(data):
        append_output(str(data))

    threading.Thread(target=start_async_client, args=(network_callback, on_protocol_ready), daemon=True).start()

if __name__ == "__main__":
    ft.app(target=flet_main)
    
'''import asyncio
import threading
import flet as ft

from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

class ChatClientProtocol(asyncio.DatagramProtocol):
    def __init__(self, ui_callback):
        self.transport = None
        self.builder = MessageBuilder()
        self.handler = ResponseHandler()
        self.server_address = ('csc4026z.link', 51825)
        self.ui_callback = ui_callback

    def connection_made(self, transport):
        self.transport = transport
        self.send(self.builder.CONNECT_request())

    def datagram_received(self, data, addr):
        self.handler.handle(data)
        if self.handler.session:
            self.builder.setSession(self.handler.session)

        # Push raw message to UI
        if self.ui_callback:
            self.ui_callback(self.handler.latest_response)

    def send(self, message):
        encoded = Codec.encode(message)
        self.transport.sendto(encoded)

async def ping_loop(protocol):
    while True:
        await asyncio.sleep(30)
        if protocol.builder.session:
            protocol.send(protocol.builder.PING_request())

def start_async_client(ui_callback, on_ready):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def start():
        transport, protocol = await loop.create_datagram_endpoint(
            lambda: ChatClientProtocol(ui_callback),
            remote_addr=('csc4026z.link', 51825)
        )
        on_ready(protocol)
        asyncio.create_task(ping_loop(protocol))

    loop.run_until_complete(start())
    loop.run_forever()

def flet_main(page: ft.Page):
    page.title = "Chat Client"
    page.theme_mode = ft.ThemeMode.DARK
    # page.scroll = "auto"

    protocol = None  # Declare it in the enclosing scope

    output = ft.TextField(value="", multiline=True, disabled=True, expand=True)

    input_box = ft.TextField(label="Message", expand=True)
    send_button = ft.ElevatedButton(text="Send", disabled=True)

    username_field = ft.TextField(label="Username", prefix_text="", on_submit=lambda e: set_username())
    channel_name = ft.TextField(label="Channel name")
    channel_desc = ft.TextField(label="Channel description")

    controls = ft.Column([
        ft.Row([username_field]),
        ft.Row([channel_name, channel_desc]),
        ft.Row([
            ft.ElevatedButton("List Channels", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LIST_request())),
            ft.ElevatedButton("Create Channel", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_CREATE_request(channel_name.value, channel_desc.value))),
            ft.ElevatedButton("Join Channel", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_JOIN_request(channel_name.value))),
            ft.ElevatedButton("Leave Channel", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LEFT_request(channel_name.value))),
        ]),
        ft.Row([
            ft.ElevatedButton("List Users", on_click=lambda e: protocol.send(protocol.builder.USER_LIST_request(None))),
            ft.ElevatedButton("Whoami", on_click=lambda e: protocol.send(protocol.builder.CHANNEL_INFO_WHOAMI_request())),
        ]),
        ft.Row([input_box, send_button]),
        output
    ])

    page.add(controls)

    def append_output(text):
        output.value += f"{text}\n"
        # output_list.controls.append(ft.Text(text))
        page.update()

    def set_username():
        name = username_field.value
        if name.startswith("clear-"):
            protocol.send(protocol.builder.SET_USERNAME_request(name))
        else:
            append_output("Username must start with 'clear-'")

    def send_message(e=None):
        msg = input_box.value
        if msg:
            protocol.send(protocol.builder.CHANNEL_MESSAGE_request(channel_name.value, msg))
            input_box.value = ""
            page.update()

    send_button.on_click = send_message
    input_box.on_submit = send_message

    def on_protocol_ready(proto):
        nonlocal protocol
        protocol = proto
        send_button.disabled = False
        page.update()

    def network_callback(data):
        append_output(str(data))

    threading.Thread(target=start_async_client, args=(network_callback, on_protocol_ready), daemon=True).start()

if __name__ == "__main__":
    ft.app(target=flet_main)

import flet as ft
import asyncio
import socket
import threading
import time
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

class ChatClientProtocol(asyncio.DatagramProtocol):
    def __init__(self, app):
        self.app = app
        self.transport = None
        self.builder = MessageBuilder()
        self.handler = ResponseHandler()
        self.server_address = ('csc4026z.link', 51825)

    def connection_made(self, transport):
        self.transport = transport
        self.app.display_message("Connection made!")
        connect_msg = self.builder.CONNECT_request()
        self.send(connect_msg)

    def datagram_received(self, data, addr):
        decoded = Codec.decode(data)
        self.handler.handle(decoded)
        self.app.process_response(decoded)
        if self.handler.session:
            self.builder.setSession(self.handler.session)

    def send(self, message):
        encoded = Codec.encode(message)
        self.transport.sendto(encoded, self.server_address)

class ChatApp:
    def __init__(self):
        self.protocol = None
        self.username = None
        self.channels = ft.ListView(expand=1, spacing=5)
        self.users = ft.ListView(expand=1, spacing=5)
        self.channel_info_text = ft.Text()
        self.user_info_text = ft.Text()
        self.chat_messages = ft.ListView(expand=True, spacing=5)
        self.current_channel = None

    async def connect(self):
        loop = asyncio.get_running_loop()
        try:
            transport, protocol = await loop.create_datagram_endpoint(
                lambda: ChatClientProtocol(self),
                remote_addr=('csc4026z.link', 51825)
            )
            self.protocol = protocol
            self.display_message("Connecting to server...")
        except Exception as e:
            self.display_message(f"Error connecting: {e}")

    def display_message(self, message):
        self.chat_messages.controls.append(ft.Text(message))
        if self.chat_page:
            self.chat_page.update()

    def process_response(self, response):
        response_type = response.get('response_type')

        if response_type == 22:  # CONNECT or DISCONNECT
            self.username = response.get('username', self.username)
            self.display_message(f"Connected Session: {response.get('session')} Username: {self.username}")
            if 'message' in response:
                self.display_message(response['message'])
            self.update_available_channels()
            self.update_connected_users()
        elif response_type == 26:  # CHANNEL_LIST_RESPONSE
            self.channels.controls.clear()
            for channel in response.get('channels', []):
                self.channels.controls.append(ft.ListTile(
                    title=ft.Text(channel),
                    on_click=lambda e, name=channel: self.show_channel_info(name)
                ))
            if response.get('next_page'):
                self.channels.controls.append(ft.ListTile(title=ft.Text("More channels available...")))
            if self.channels_page:
                self.channels_page.update()
        elif response_type == 35:  # USER_LIST_RESPONSE
            self.users.controls.clear()
            for user in response.get('users', []):
                self.users.controls.append(ft.ListTile(
                    title=ft.Text(user),
                    on_click=lambda e, name=user: self.show_user_info(name)
                ))
            if response.get('next_page'):
                self.users.controls.append(ft.ListTile(title=ft.Text("More users available...")))
            if self.users_page:
                self.users_page.update()
        elif response_type == 27:  # CHANNEL_INFO_RESPONSE
            self.channel_info_text.value = f"Channel: {response.get('channel')}\nDescription: {response.get('description')}\nMembers: {', '.join(response.get('members', []))}"
            if self.channel_info_dialog and not self.channel_info_dialog.open:
                self.channel_info_dialog.open = True
                self.page.update()
            elif self.channel_info_dialog and self.channel_info_dialog.open:
                self.page.update()
        elif response_type == 31:  # WHOIS_RESPONSE
            self.user_info_text.value = f"Username: {response.get('username')}\nStatus: {response.get('status')}\nChannels: {', '.join(response.get('channels', []))}\nTransport: {response.get('transport')}"
            if response.get('transport') == 'wireguard':
                self.user_info_text.value += f"\nWireguard Key: {response.get('wireguard_public_key')}"
            if self.whois_dialog and not self.whois_dialog.open:
                self.whois_dialog.open = True
                self.page.update()
            elif self.whois_dialog and self.whois_dialog.open:
                self.page.update()
        elif response_type == 30: # CHANNEL_MESSAGE_RESPONSE
            self.display_message(f"{response.get('channel')} {response.get('username')} sent: {response.get('message')}")
        elif response_type == 33: # USER_MESSAGE_RESPONSE
            self.display_message(f"DM from {response.get('from_username')} {response.get('message')}")
        elif response_type == 25: # CHANNEL_CREATE_RESPONSE
            self.display_message(f"Channel Created: {response.get('channel')} - {response.get('description')}")
            self.update_available_channels()
        elif response_type == 28: # CHANNEL_JOIN_RESPONSE
            self.display_message(f"{response.get('username', 'Unknown')} joined channel {response.get('channel', 'Unknown')}")
            if self.current_channel == response.get('channel'):
                self.send_channel_info_request(self.current_channel)
        elif response_type == 29: # CHANNEL_LEFT_RESPONSE
            self.display_message(f"{response.get('username', 'Unknown')} left channel {response.get('channel', 'Unknown')}")
            if self.current_channel == response.get('channel'):
                self.send_channel_info_request(self.current_channel)
        elif response_type == 34: # SET_USERNAME_RESPONSE
            old_username = response.get('old_username')
            new_username = response.get('new_username')
            if old_username and new_username:
                self.username = new_username
                self.display_message(f"Username changed from {old_username} to {new_username}")
            elif new_username:
                self.username = new_username
                self.display_message(f"Username set to {new_username}")
        elif response_type == 21: # OK_RESPONSE
            self.display_message("OK: Server successfully processed request.")
        elif response_type == 20: # ERROR_RESPONSE
            self.display_message(f"Error from server: {response.get('error', 'No error message provided.')}")
        elif response_type == 36: # SERVER_MESSAGE_RESPONSE
            self.display_message(f"Server message: {response.get('message')}")
        elif response_type == 37: # SERVER_SHUTDOWN_RESPONSE
            self.display_message(f"Server is shutting down. {response.get('message')}")
            self.protocol = None

    def set_username(self, username: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.SET_USERNAME_request(username))

    def update_available_channels(self):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_LIST_request())

    def create_channel(self, name: str, description: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_CREATE_request(name, description))

    def join_channel(self, name: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_JOIN_request(name))
            self.current_channel = name
            self.chat_messages.controls.clear()
            if self.chat_page:
                self.chat_page.update()

    def leave_channel(self, name: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_LEFT_request(name))
            if self.current_channel == name:
                self.current_channel = None
                self.chat_messages.controls.clear()
                if self.chat_page:
                    self.chat_page.update()

    def send_channel_message(self, channel: str, message: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_MESSAGE_request(channel, message))

    def update_connected_users(self, channel: str = None):
        if self.protocol:
            self.protocol.send(self.protocol.builder.USER_LIST_request(channel))

    def show_channel_info(self, name: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_INFO_request(name))

    def show_user_info(self, name: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.WHOIS_request(name))

    def send_direct_message(self, to: str, message: str):
        if self.protocol:
            self.protocol.send(self.protocol.builder.USER_MESSAGE_request(to, message))

    def whoami(self):
        if self.protocol:
            self.protocol.send(self.protocol.builder.CHANNEL_INFO_WHOAMI_request())

    def disconnect(self):
        if self.protocol:
            self.protocol.send(self.protocol.builder.DISCONNECT_request())
            self.protocol = None
            self.display_message("Disconnected.")

    def build_main_view(self):
        self.username_input = ft.TextField(label="Username")
        self.set_username_button = ft.ElevatedButton("Set Username", on_click=lambda _: self.set_username(self.username_input.value))
        self.channel_name_input = ft.TextField(label="Channel Name")
        self.channel_desc_input = ft.TextField(label="Description")
        self.create_channel_button = ft.ElevatedButton("Create Channel", on_click=lambda _: self.create_channel(self.channel_name_input.value, self.channel_desc_input.value))

        return ft.Column([
            self.username_input,
            self.set_username_button,
            ft.Divider(),
            ft.Text("Available Channels", weight=ft.FontWeight.BOLD),
            ft.Container(self.channels, height=200),
            ft.Row([
                ft.Expanded(self.channel_name_input),
                self.create_channel_button
            ]),
            ft.Divider(),
            ft.Text("Connected Users", weight=ft.FontWeight.BOLD),
            ft.Container(self.users, height=200),
        ])

    def build_chat_view(self):
        self.message_input = ft.TextField(label="Message")
        self.send_button = ft.ElevatedButton("Send", on_click=lambda _: self.send_channel_message(self.current_channel, self.message_input.value) if self.current_channel else None)
        return ft.Column([
            ft.Container(self.chat_messages, height=300, border=ft.border.all(1)),
            ft.Row([
                ft.Expanded(self.message_input),
                self.send_button
            ])
        ])

    def build_channels_page(self):
        self.channels_page = ft.Column([
            ft.Text("Available Channels", weight=ft.FontWeight.BOLD),
            ft.Expanded(self.channels),
            ft.ElevatedButton("Back to Main", on_click=lambda _: self.page.go('/'))
        ])
        return ft.View(
            '/channels',
            [
                ft.AppBar(title=ft.Text("Channels")),
                self.channels_page
            ]
        )

    def build_users_page(self):
        self.users_page = ft.Column([
            ft.Text("Connected Users", weight=ft.FontWeight.BOLD),
            ft.Expanded(self.users),
            ft.ElevatedButton("Back to Main", on_click=lambda _: self.page.go('/'))
        ])
        return ft.View(
            '/users',
            [
                ft.AppBar(title=ft.Text("Users")),
                self.users_page
            ]
        )

    def build_dm_dialog(self):
        self.dm_recipient_input = ft.TextField(label="Recipient")
        self.dm_message_input = ft.TextField(label="Message")
        self.dm_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Send Direct Message"),
            content=ft.Column([self.dm_recipient_input, self.dm_message_input]),
            actions=[
                ft.TextButton("Send", on_click=lambda _: self.send_direct_message(self.dm_recipient_input.value, self.dm_message_input.value) and self.dm_dialog.close() and self.page.update()),
                ft.TextButton("Cancel", on_click=lambda _: self.dm_dialog.close() and self.page.update()),
            ],
        )
        return self.dm_dialog

    def build_channel_info_dialog(self):
        self.channel_info_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Channel Information"),
            content=self.channel_info_text,
            actions=[
                ft.TextButton("OK", on_click=lambda _: self.channel_info_dialog.close() and self.page.update()),
            ],
        )
        return self.channel_info_dialog

    def build_whois_dialog(self):
        self.whois_dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("User Information"),
            content=self.user_info_text,
            actions=[
                ft.TextButton("OK", on_click=lambda _: self.whois_dialog.close() and self.page.update()),
            ],
        )
        return self.whois_dialog

    def route_change(self, route):
        self.page.views.clear()
        if self.page.route == '/':
            self.main_view = self.build_main_view()
            self.page.views.append(
                ft.View(
                    '/',
                    [
                        ft.AppBar(title=ft.Text("Chat Client")),
                        self.main_view,
                        ft.ElevatedButton("List Channels", on_click=lambda _: self.page.go('/channels')),
                        ft.ElevatedButton("List Users", on_click=lambda _: self.page.go('/users')),
                        ft.ElevatedButton("Direct Message", on_click=lambda _: self.page.dialog = self.dm_dialog and self.dm_dialog.open_modal()),
                        ft.ElevatedButton("Who Am I?", on_click=lambda _: self.whoami()),
                        ft.ElevatedButton("Disconnect", on_click=lambda _: self.disconnect()),
                    ]
                )
            )
        elif self.page.route == '/channels':
            self.page.views.append(self.build_channels_page())
        elif self.page.route == '/users':
            self.page.views.append(self.build_users_page())
        elif self.page.route.startswith('/chat/'):
            channel_name = self.page.route.split('/')[2]
            self.current_channel = channel_name
            self.chat_page = ft.View(
                f'/chat/{channel_name}',
                [
                    ft.AppBar(title=ft.Text(f"Chatting in {channel_name}")),
                    self.build_chat_view(),
                    ft.ElevatedButton("Leave Channel", on_click=lambda _: self.leave_channel(channel_name) and self.page.go('/')),
                ]
            )
            self.page'''