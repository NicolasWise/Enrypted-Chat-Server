import asyncio
import threading
import flet as ft
import time

# ChatClient imports
from ChatClientProtocol import ChatClientProtocol
from ChatClientProtocol import ping_loop

# Protocol and Messages imports
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

# UI Colours
PRIMARY_BG = ft.Colors.BLUE_GREY_50
ACCENT_COLOR = ft.Colors.TEAL_200
PANEL_SHADOW = ft.BoxShadow(
    spread_radius=1,
    blur_radius=10,
    color=ft.Colors.BLUE_GREY_100,
    offset=ft.Offset(0, 2)
)

def start_async_client(ui_callback, on_ready):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def start():
        transport, protocol = await loop.create_datagram_endpoint(
            lambda: ChatClientProtocol(ui_callback, encrypted=True),
            remote_addr=('csc4026z.link', 51820)
        )
        on_ready(protocol)
        asyncio.create_task(ping_loop(protocol))

    loop.run_until_complete(start())
    loop.run_forever()

# MAIN UI CONTROLS
def flet_main(page: ft.Page):
    page.title = "Chat Client"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)

    page.padding = 10

    current_users = []

    shutdown_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Confirm Shutdown"),
        content=ft.Text("Are you sure you want to exit?"),
        actions=[
            ft.OutlinedButton("Cancel", on_click=lambda e: close_modal()),
            ft.TextButton("Exit", on_click=lambda e: shutdown_app()),
        ],
        actions_alignment=ft.MainAxisAlignment.END
    )
    page.dialog = shutdown_dialog

    protocol = None

    user_offset = 0 

    # Shared UI Elements
    input_box = ft.TextField(label="Message", expand=True)
    send_button = ft.ElevatedButton(text="Send", disabled=True)

    # Banner for errors
    banner = ft.Banner(
        bgcolor=ft.Colors.RED_100,
        leading=ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.RED, size=40),
        content=ft.Text(""),
        actions=[
            ft.TextButton("Dismiss", on_click=lambda e: page.close(banner)),
        ],
    )
    page.banner = banner

    dm_user_dropdown = ft.Dropdown(label="Select user to DM", options=[])
    dm_input_field = ft.TextField(label="Message", multiline=True)
    dm_send_btn = ft.ElevatedButton("Send", on_click=lambda e: send_dm_to_selected())

    dm_output_list = ft.ListView(expand=True, spacing=10, auto_scroll=True)

    userinfo_dropdown = ft.Dropdown(label="Select username for info", options=[])
    
    async def show_error_banner_async(message):
        banner.content.value = message
        page.open(banner)
        page.update()

        # Let the UI show the banner before sleeping
        await asyncio.sleep(0.1)
        
        # Now sleep before auto-dismiss
        await asyncio.sleep(2)

        # Close and update page
        page.close(banner)
        page.update()

    async def show_shutdown_async():
        page.open(shutdown_dialog)
        page.update()

    # Output sections
    output_list_username = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    output_list_users = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    output_list_channels = ft.ListView(expand=True, spacing=10, auto_scroll=True)

    # Content callbacks
    def append_output_username(text):
        output_list_username.controls.append(ft.Text(text, selectable=True))
        page.update()

    def handle_user_list_update(text):
        nonlocal user_offset

        if text == "[TRIGGER_NEXT_USER_PAGE]":
            user_offset += 20
            protocol.send(protocol.builder.USER_LIST_request(offset=user_offset))
            return

        lines = text.splitlines()

        if any(line.startswith("WHOIS:") for line in lines):
            output_list_users.controls.clear()

        if user_offset == 0:
            current_users.clear()
            userinfo_dropdown.options.clear()
            dm_user_dropdown.options.clear()
        
        for line in lines:
            if line.startswith("📩 DM from "):
                dm_output_list.controls.append(ft.Text(line, selectable=True))
                continue

            if line.startswith("🟣 You to "):
                dm_output_list.controls.append(ft.Text(line, italic=True))

            # Handle WHOIS response line
            if line.startswith("WHOIS:") or line.startswith("Channels:") or line.startswith("Transport:") or line.startswith("Wireguard Key:"):
                output_list_users.controls.append(
                    ft.Container(
                        content=ft.Text(line, selectable=True, color=ft.Colors.BLUE_GREY, weight=ft.FontWeight.BOLD),
                        padding=10,
                        bgcolor=PRIMARY_BG,
                        border_radius=10,
                        margin=ft.margin.symmetric(vertical=5),
                    )
                )
                continue

            if line.startswith("User List:"):
                continue  # Skip header
            username = line.strip()

            # Avoid duplicates and checks own username is not added
            if username not in current_users and username != response_handler.username:
                current_users.append(username)
                userinfo_dropdown.options.append(ft.dropdown.Option(key=username, text=username))
                if username.startswith("clear"):
                    dm_user_dropdown.options.append(ft.dropdown.Option(key=username, text=username))

        page.update()

    def append_output_channels(text):
        output_list_channels.controls.append(ft.Text(text, selectable=True))
        page.update()

    username_field = ft.TextField(label="Username", prefix_text="")
    def set_username():
        name = "clear-" + username_field.value
        if name.startswith("clear-"):
            protocol.send(protocol.builder.SET_USERNAME_request(name))
        else:
            append_output_username("Username must start with 'clear-'")

    my_username_panel = ft.Container(
        content=ft.Column([
            ft.Text("👤 Profile & Identity", size=24, weight="bold"),
            ft.Text("Manage your username and session details below.", size=14, italic=True, color=ft.Colors.GREY_600),
            ft.Divider(),
            ft.Row([
                username_field,
                ft.ElevatedButton("Set Username",
                                  icon=ft.Icons.SEND,
                                  on_click=lambda e: set_username()
                                )
                    ], spacing=10),
            ft.ElevatedButton("Who am I?", 
                              icon=ft.Icons.BADGE, 
                              on_click=lambda e: protocol.send(protocol.builder.CHANNEL_INFO_WHOAMI_request()),
                              style=ft.ButtonStyle(bgcolor=ACCENT_COLOR, color=ft.Colors.WHITE)
                            ),
            ft.Divider(),
            ft.Text("📜 Username Activity Log", size=16, weight="w600"),
            ft.Container(content=output_list_username, padding=10, bgcolor=PRIMARY_BG, border_radius=10, expand=True),
        ]),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )

    def who_is_username():
        protocol.send(protocol.builder.WHOIS_request(userinfo_dropdown.value))

    users_panel = ft.Container(
        content=ft.Column([
            ft.Text("👥 Active Users", size=24, weight="bold"),
            ft.Text("Browse users and get details about their status or channels.", size=14, italic=True, color=ft.Colors.GREY_600),
            ft.Divider(),

            ft.Row([
                ft.ElevatedButton(
                    "Refresh List",
                    icon=ft.Icons.REFRESH,
                    on_click=lambda e: reset_and_list_users()
                )
            ], alignment=ft.MainAxisAlignment.START),

            ft.Row([
                userinfo_dropdown,
                ft.ElevatedButton(
                    "Who is this?",
                    icon=ft.Icons.SEARCH,
                    on_click=lambda e: who_is_username()
                )
            ], spacing=10),

            ft.Divider(),
            ft.Text("📋 User Info / Activity Log", size=16, weight="w600"),
            ft.Container(
                content=output_list_users,
                padding=10,
                bgcolor=PRIMARY_BG,
                border_radius=10,
                expand=True
            )
        ]),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )

    channel_name = ft.TextField(label="Channel name")
    channel_desc = ft.TextField(label="Channel description")

    channels_panel = ft.Container(
        content=ft.Column([
            ft.Text("💬 Channels", size=24, weight="bold"),
            ft.Text("Create, join, or view channel conversations below.", size=14, italic=True, color=ft.Colors.GREY_600),
            ft.Divider(),

            # Input fields
            ft.Text("Create or Join a Channel", size=16, weight="w600"),
            ft.Row([
                channel_name,
                channel_desc
            ], spacing=10),

            ft.Row([
                ft.ElevatedButton("List Channels", icon=ft.Icons.LIST, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LIST_request())),
                ft.ElevatedButton("Create Channel", icon=ft.Icons.ADD, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_CREATE_request(channel_name.value, channel_desc.value))),
                ft.ElevatedButton("Join", icon=ft.Icons.LOGIN, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_JOIN_request(channel_name.value))),
                ft.ElevatedButton("Leave", icon=ft.Icons.LOGOUT, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LEFT_request(channel_name.value))),
            ], spacing=10),

            ft.Divider(),

            ft.Text("📝 Send a Message", size=16, weight="w600"),
            ft.Row([
                input_box,
                send_button
            ], spacing=10),

            ft.Divider(),

            ft.Text("📡 Channel Activity", size=16, weight="w600"),
            ft.Container(
                content=output_list_channels,
                padding=10,
                bgcolor=PRIMARY_BG,
                border_radius=10,
                expand=True
            )
        ]),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )

    dm_panel = ft.Container(
        content=ft.Column([
            ft.Text("✉️ Direct Messages", size=24, weight="bold"),
            ft.Text("Send and receive private messages from other users.", size=14, italic=True, color=ft.Colors.GREY_600),
            ft.Divider(),

            # User selection & message input
            ft.Text("Send a New Message", size=16, weight="w600"),
            ft.Row([
                dm_user_dropdown,
                ft.ElevatedButton(
                    "Send",
                    icon=ft.Icons.SEND,
                    on_click=lambda e: send_dm_to_selected()
                )
            ], spacing=10),

            dm_input_field,

            ft.Divider(),

            # Inbox display
            ft.Text("📥 Inbox", size=16, weight="w600"),
            ft.Container(content=dm_output_list, padding=10, bgcolor=PRIMARY_BG, border_radius=10, expand=True)
        ]),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )

    content_area = ft.Column(controls=[my_username_panel], expand=True)

    async def show_banner_wrapper():
        await show_error_banner_async("Select a user and type a message.")

    def send_dm_to_selected():
        user = dm_user_dropdown.value
        message = dm_input_field.value.strip()

        if user and message:
            # Send the DM (let server validate)
            protocol.send(protocol.builder.USER_MESSAGE_request(user, message))
            dm_input_field.value = ""
            page.update()
        else:
            page.run_task(show_banner_wrapper)

    def switch_panel(index):
        content_area.controls.clear()
        match index:
            case 0: content_area.controls.append(my_username_panel)
            case 1: content_area.controls.append(users_panel)
            case 2: content_area.controls.append(channels_panel)
            case 3: content_area.controls.append(dm_panel)
        page.update()

    nav_rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        destinations=[
            ft.NavigationRailDestination(icon=ft.Icons.PERSON, label="My Username"),
            ft.NavigationRailDestination(icon=ft.Icons.GROUP, label="Users"),
            ft.NavigationRailDestination(icon=ft.Icons.CHAT, label="Channels"),
            ft.NavigationRailDestination(icon=ft.Icons.MAIL, label="DMs"),
        ],
        on_change=lambda e: switch_panel(e.control.selected_index),
        bgcolor=PRIMARY_BG,
    )

    page.add(
        ft.Row([
            nav_rail,
            ft.VerticalDivider(width=1),
            content_area
        ], expand=True)
    )

    def reset_and_list_users():
        nonlocal user_offset
        user_offset = 0

        output_list_users.controls.clear()
        userinfo_dropdown.options.clear()
        dm_user_dropdown.options.clear()

        protocol.send(protocol.builder.USER_LIST_request(offset=user_offset))
        for username in current_users:
            output_list_users.controls.append(ft.Text(username, selectable=True))

        page.update()

    # === Shutdown Dialog ===
    def show_modal_shutdown_warning():
        print("Shutdown dialog triggered")
        page.open(shutdown_dialog)

    def close_modal():
        page.close(shutdown_dialog)

    def shutdown_app():
        page.window.destroy()

    page.add(
        ft.Row([
            ft.ElevatedButton("Shutdown", on_click=lambda e: show_modal_shutdown_warning())
        ], alignment=ft.MainAxisAlignment.END)
    )

    def send_message(e=None):
        msg = input_box.value
        if msg:
            protocol.send(protocol.builder.CHANNEL_MESSAGE_request(channel_name.value, msg))
            input_box.value = ""
            page.update()

    send_button.on_click = send_message
    input_box.on_submit = send_message

    def on_protocol_ready(proto):
        nonlocal protocol, user_offset
        protocol = proto
        send_button.disabled = False
        page.update()

        async def wait_and_request_user_list():
        # Wait until the session is initialised
            while not protocol.builder.session:
                await asyncio.sleep(0.05)
            # Now send the request
            protocol.send(protocol.builder.USER_LIST_request(offset=0))

        page.run_task(wait_and_request_user_list)

    # Handling all 'tabs' and their outputs
    response_handler = ResponseHandler(
        ui_callbacks={
            'channel_event': append_output_channels,
            'user_event': handle_user_list_update,
            'self_event': append_output_username,
            'error': lambda msg: asyncio.create_task(show_error_banner_async(f"{msg}")),
            'shutdown': lambda msg=None: asyncio.create_task(show_shutdown_async()),
        }, 
    )

    def network_callback(data):
        response_handler.handle(data)

    threading.Thread(target=start_async_client, args=(network_callback, on_protocol_ready), daemon=True).start()

if __name__ == "__main__":
    ft.app(target=flet_main)