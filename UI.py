import asyncio
import threading
import flet as ft

# ChatClient imports
from ChatClientProtocol import ChatClientProtocol
from ChatClientProtocol import ping_loop

# Protocol and Messages imports
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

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
    page.theme_mode = ft.ThemeMode.LIGHT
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

    input_box = ft.TextField(label="Message", expand=True) # For sending messages
    send_button = ft.ElevatedButton(text="Send", disabled=True)

    username_field = ft.TextField(label="Username", prefix_text="clear-", on_submit=lambda e: set_username())
    channel_name = ft.TextField(label="Channel name")
    channel_desc = ft.TextField(label="Channel description")

    controls = ft.Column([
        ft.Row([username_field,
                ft.ElevatedButton("Set Username", on_click=lambda e: set_username())
                ]),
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
        name = "clear-" + username_field.value # change once using encryption 
        if name.startswith("clear-"):
            protocol.send(protocol.builder.SET_USERNAME_request(name))
        else:
            append_output("Username must start with 'clear-'") # change 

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