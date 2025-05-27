import asyncio
import threading
import flet as ft
import time

# ChatClient imports
from ChatClientProtocol import ChatClientProtocol
from ChatClientProtocol import ping_loop

# Protocol imports
from messages.ResponseHandler import ResponseHandler

# UI Colours
PRIMARY_BG = ft.Colors.BLUE_GREY_50
ACCENT_COLOR = ft.Colors.TEAL_200
PANEL_SHADOW = ft.BoxShadow(
    spread_radius=1,
    blur_radius=10,
    color=ft.Colors.BLUE_GREY_100,
    offset=ft.Offset(0, 2)
)

# Track last DM sent
global_last_dm_target = None
global_last_dm_message = None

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
    # Global variables
    current_users = []
    pending_dm = {"to": None, "message": None, "acknowledged": False}
    channel_offset = 0
    protocol = None
    user_offset = 0 
    pending_shutdown = False
    dm_histories = {}  # key = username, value = ListView()
    current_channel = ""

    page.title = "Chat Client"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.padding = 10

    # Shows initial welcome message
    def show_welcome_toast(message):
        snack_bar = ft.SnackBar(
            content=ft.Text(message, color=ft.Colors.WHITE),
            bgcolor=ft.Colors.TEAL,
            duration=2500,  # Auto-hide after 3 seconds
            behavior=ft.SnackBarBehavior.FLOATING,  # Doesn't push content down
            show_close_icon=True,
            dismiss_direction=ft.DismissDirection.HORIZONTAL
            )
        page.open(snack_bar)
        page.update()

    def update_status(message):
        status_text.value = message
        page.update()

    input_box = ft.TextField(label="Message", expand=True)
    send_button = ft.ElevatedButton(text="Send", disabled=True)

    # Banner for errors
    banner = ft.Banner(
        bgcolor=ft.Colors.TEAL_100,
        leading=ft.Icon(ft.Icons.ERROR_OUTLINE, color=ft.Colors.TEAL, size=40),
        content=ft.Text(""),
        actions=[
            ft.TextButton("Dismiss", on_click=lambda e: page.close(banner)),
        ],
    )
    page.banner = banner

    # Input sections
    username_field = ft.TextField(label="Username", prefix_text="")
    dm_user_dropdown = ft.Dropdown(label="Select user to DM", options=[], width=550)
    dm_input_field = ft.TextField(label="Message", multiline=True)
    userinfo_dropdown = ft.Dropdown(label="Select username for info", options=[], width=250)
    channel_name = ft.TextField(label="Channel name", expand=True)
    channel_desc = ft.TextField(label="Channel description", expand=True)
    # Output sections
    output_list_username = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    output_list_users = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    output_list_channels_controls = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    output_list_channels_messages = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    # output_list_channels = ft.ListView(expand=True, spacing=10, auto_scroll=True)
    dm_tabs = ft.Tabs(tabs=[], expand=True, animation_duration=300, tab_alignment=ft.TabAlignment.START,)
    channel_controls_container = ft.Container(visible=True)
    channel_chat_view = ft.Container(visible=False)

    # How sent DMs are formatted
    def sent_dm_bubble(text, timestamp):
        return ft.Container(
            alignment=ft.alignment.center_right,
            padding=5,
            margin=ft.margin.only(top=2, bottom=2, left=50),
            bgcolor=ft.Colors.TEAL_300,
            border_radius=10,
            content=ft.Column([
                ft.Text(text, color=ft.Colors.WHITE, size=12),
                ft.Row([
                    ft.Text(timestamp, size=9, color=ft.Colors.GREY_200),
                    ft.Icon(ft.Icons.CHECK, size=10, color=ft.Colors.GREY_200)
                ], alignment=ft.MainAxisAlignment.END),
            ], tight=True),
        )
    # How received DMs are formatted
    def received_dm_bubble(sender, text, timestamp):
        return ft.Container(
            alignment=ft.alignment.center_left,
            padding=5,
            margin=ft.margin.only(top=2, bottom=2, right=50),
            bgcolor=ft.Colors.BLUE_GREY_100,
            border_radius=10,
            content=ft.Column([
                ft.Text(f"{sender}:", weight="bold", color=ft.Colors.BLUE_GREY_700, size=11),
                ft.Text(text, color=ft.Colors.BLACK, size=12),
                ft.Row([
                    ft.Text(timestamp, size=9, color=ft.Colors.GREY_600),
                ], alignment=ft.MainAxisAlignment.END),
            ], tight=True),
        )
    
    # Function to handle joining a channel and updating the view
    def join_selected_channel():
        nonlocal current_channel
        current_channel = channel_name.value
        protocol.send(protocol.builder.CHANNEL_JOIN_request(current_channel))
        if current_channel:
            output_list_channels_messages.controls.clear()
            channel_dropdown.value = ""
            channel_name.value = ""
            channel_controls_container.visible = False
            channel_chat_view.visible = True
            page.update()

    # Function to leave channel and return to controls view
    def leave_channel_view():
        nonlocal current_channel
        if current_channel:
            protocol.send(protocol.builder.CHANNEL_LEFT_request(current_channel))
        current_channel = ""
        output_list_channels_controls.controls.clear()
        channel_chat_view.visible = False
        channel_controls_container.visible = True
        input_box.value = ""
        reset_channel_list()
        page.update()

    # Automatically join the created channel
    def handle_create_and_join():
        nonlocal current_channel
        name = channel_name.value
        desc = channel_desc.value
        channel_name.value = ""
        channel_desc.value = ""
        current_channel = name
        protocol.send(protocol.builder.CHANNEL_CREATE_request(name, desc))
        if name:
            output_list_channels_messages.controls.clear()
            channel_controls_container.visible = False
            channel_chat_view.visible = True
            page.update()

    def render_channel_message(sender, message, timestamp, is_self=False):
        return ft.Container(
            padding=ft.padding.symmetric(horizontal=5, vertical=2),
            content=ft.Row([
                ft.Text(f"{'You' if is_self else sender}:", weight="bold", color=ft.Colors.TEAL_700 if is_self else ft.Colors.BLUE_GREY_700),
                ft.Text(message, selectable=True),
                ft.Text(f"({timestamp})", italic=True, color=ft.Colors.GREY_500, size=10)
            ],
            spacing=8)
        )

    # For displaying errors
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

    def who_is_username():
        protocol.send(protocol.builder.WHOIS_request(userinfo_dropdown.value))

    # CONTENT CALLBACKS
    # For displaying my username info
    def append_output_username(text):
        output_list_username.controls.append(ft.Text(text, selectable=True))
        page.update()

    # For populating dropdown on available users to dm
    def populate_user_dropdowns(user_list):
        if user_list == "AUTO_REQUEST": # For autofilling dropdown on start
            protocol.send(protocol.builder.USER_LIST_request(offset=0))
            return
            
        nonlocal user_offset
        if user_offset == 0: # If on the first page of active users
            current_users.clear()
            userinfo_dropdown.options.clear()
            dm_user_dropdown.options.clear()

        for username in user_list:
            if username not in current_users and username != response_handler.username:
                current_users.append(username)
                userinfo_dropdown.options.append(ft.dropdown.Option(key=username, text=username))
                dm_user_dropdown.options.append(ft.dropdown.Option(key=username, text=username))
        page.update()

    def populate_active_channels(channel_list):
        if channel_list == "AUTO_REQUEST":
            protocol.send(protocol.builder.CHANNEL_LIST_request(offset=0))
            return
        

    # For handling DMs, displaying who is a username, and populating users who can be DMd
    def handle_user_event(text):
        # Handling DMs:
        if text.startswith("DM from"):
            try:
                prefix, content = text.split(":", 1)
                sender = prefix.replace("DM from", "").strip()
                timestamp = time.strftime("%H:%M")

                # Add tab if not already
                if sender not in dm_histories:
                    dm_histories[sender] = ft.ListView(expand=True, spacing=5, auto_scroll=True)
                    dm_tabs.tabs.append(ft.Tab(text=sender, content=dm_histories[sender]))

                # Add message
                dm_histories[sender].controls.append(received_dm_bubble(sender, content.strip(), timestamp))
                page.update()

                # If user is NOT on the DM panel (index 3), show a SnackBar notifying of incoming DM
                if nav_rail.selected_index != 3:
                    snack_bar = ft.SnackBar(
                        content=ft.Text(f"📩 New DM from {sender}", color=ft.Colors.WHITE),
                        bgcolor=ft.Colors.TEAL_400,
                        duration=2000,
                        behavior=ft.SnackBarBehavior.FLOATING,
                        show_close_icon=True
                    )
                    page.open(snack_bar) 
                    page.update()
            except Exception as e:
                print("Failed to parse incoming DM:", e)
        elif text.startswith("User List") or text=="[TRIGGER_NEXT_USER_PAGE]" or text.startswith("WHOIS"):
            handle_user_list_update(text)
            page.update()
        else:
            output_list_username.controls.append(ft.Text(text, selectable=True))
            page.update()

    # Handles outputting list of active users and outputting who is info
    def handle_user_list_update(text):
        nonlocal user_offset

        # Removes extra headings
        if text == "[TRIGGER_NEXT_USER_PAGE]":
            user_offset += 20
            protocol.send(protocol.builder.USER_LIST_request(offset=user_offset))
            return

        lines = text.splitlines()

        # Displaying WHOIS info
        if any(line.startswith("WHOIS:") for line in lines):
            output_list_users.controls.clear()

        if user_offset == 0:
            current_users.clear()
            userinfo_dropdown.options.clear()
            dm_user_dropdown.options.clear()
        
        for line in lines:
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
                dm_user_dropdown.options.append(ft.dropdown.Option(key=username, text=username))
                output_list_users.controls.append(ft.Text(username, selectable=True))
        page.update()

    # Handles channel output
    def append_output_channels(text):
        nonlocal channel_offset

        if text == "[TRIGGER_NEXT_CHANNEL_PAGE]":
            channel_offset += 10  # each page has 10 channels
            protocol.send(protocol.builder.CHANNEL_LIST_request(offset=channel_offset))
            return
        print("CURRENT CHANNEL: " + current_channel)
        # Handle incoming chat messages
        if text.startswith("[") and "]" in text:
            try:
                channel_bracket_end = text.index("]")
                channel_name_received = text[1:channel_bracket_end]
                msg_content = text[channel_bracket_end + 1:].strip()
                timestamp = time.strftime("%H:%M")
                
                # Only display if we're in this channel
                if channel_name_received == current_channel:
                    if ":" in msg_content:
                        sender, message = msg_content.split(":", 1)
                        if sender.strip() == response_handler.username:
                            return  # Don't show your own message again
                        output_list_channels_messages.controls.append(
                            render_channel_message(sender.strip(), message.strip(), timestamp, is_self=False)
                        )
                    '''if msg_content.startswith(f"{response_handler.username}:"):
                        # It's your own message, which you've already displayed manually
                        return
                    timestamp = time.strftime("%H:%M")
                    output_list_channels_messages.controls.append(
                        ft.Container(
                            content=ft.Text(f"{msg_content} ({timestamp})", selectable=True),
                            padding=5
                        )
                    )'''
                    page.update()
                return
            except Exception as e:
                print("Error parsing channel message:", e)
                return

        lines = text.splitlines()
        for line in lines:
            if line == "There are currently no active channels, create one to start chatting!":
                output_list_channels_controls.controls.append(
                    ft.Text(line, color=ft.Colors.BLUE_GREY_700, selectable=True)
                )
                continue  

            if line.startswith("Channel List:"):
                continue  # Skip header

            elif line.startswith("Channel Info:"):
                output_list_channels_controls.controls.append(
                    ft.Text(line, weight="bold", color=ft.Colors.TEAL_700, selectable=True)
                )
            elif line.startswith("Members:"):
                members = line.replace("Members: ", "").split(", ")
                for member in members:
                    output_list_channels_controls.controls.append(
                        ft.Text(f"👤 {member}", color=ft.Colors.BLUE_GREY_700, selectable=True)
                    )
            elif "joined" in line or "left" in line:
                output_list_channels_messages.controls.append(
                    ft.Text(line, italic=True, color=ft.Colors.GREY_600, selectable=True)
                )
            else:
                channel_name_text = line.strip()
                if not any(opt.key == channel_name_text for opt in channel_dropdown.options):
                    channel_dropdown.options.append(
                        ft.dropdown.Option(key=channel_name_text, text=channel_name_text)
                    )

        page.update()

    def set_username():
        name = username_field.value
        protocol.send(protocol.builder.SET_USERNAME_request(name))

    # Displaying banner for dming user
    async def show_banner_wrapper():
        await show_error_banner_async("Select a user and type a message.")

    # Handles sending dms to users (if acknowledged a new chat with user starts else error displayed)
    def send_dm_to_selected():
        message = dm_input_field.value.strip()

        # Priority 1: dropdown if a user is selected
        if dm_user_dropdown.value:
            target_user = dm_user_dropdown.value
            dm_user_dropdown.value = None  # Clear the dropdown after using it
        # Priority 2: fall back to selected tab if available
        elif 0 <= dm_tabs.selected_index < len(dm_tabs.tabs):
            target_user = dm_tabs.tabs[dm_tabs.selected_index].text
        else:
            target_user = None

        if target_user and message:
            pending_dm["to"] = target_user
            pending_dm["message"] = message
            pending_dm["acknowledged"] = False
            protocol.send(protocol.builder.USER_MESSAGE_request(target_user, message))
            dm_input_field.value = ""
            page.update()

            async def delayed_check():
                await asyncio.sleep(2)
                if not pending_dm["acknowledged"]:
                    await show_error_banner_async(f"Server was unable to deliver message to {target_user}.")

            page.run_task(delayed_check)
        else:
            page.run_task(show_banner_wrapper)

    '''def send_dm_to_selected():
        message = dm_input_field.value.strip()

        # Use tab selection if available
        selected_tab_index = dm_tabs.selected_index
        if 0 <= selected_tab_index < len(dm_tabs.tabs):
            target_user = dm_tabs.tabs[selected_tab_index].text
        else:
            # Fallback to dropdown if no tab is selected (initial message)
            target_user = dm_user_dropdown.value

        if target_user and message:
            pending_dm["to"] = target_user
            pending_dm["message"] = message
            pending_dm["acknowledged"] = False
            protocol.send(protocol.builder.USER_MESSAGE_request(target_user, message))
            dm_input_field.value = ""
            dm_user_dropdown.value = ""  # Clear dropdown after sending
            page.update()

            async def delayed_check():
                await asyncio.sleep(3)
                if not pending_dm["acknowledged"]:
                    await show_error_banner_async(f"Server was unable to deliver message to {target_user}.")

            page.run_task(delayed_check)
        else:
            page.run_task(show_banner_wrapper)'''

    '''def send_dm_to_selected():
        user = dm_user_dropdown.value
        message = dm_input_field.value.strip()

        if user and message:
            pending_dm["to"] = user 
            pending_dm["message"] = message
            pending_dm["acknowledged"] = False
            protocol.send(protocol.builder.USER_MESSAGE_request(user, message)) # Send dm request to server
            dm_input_field.value = ""
            # dm_user_dropdown.value = 

            # Handles unacknowledged dm requests 
            async def delayed_check():
                await asyncio.sleep(3)
                if not pending_dm["acknowledged"]: 
                    await show_error_banner_async(f"Server was unable to deliver message to {user}.") # Displays message to user

            page.run_task(delayed_check)
        else:
            page.run_task(show_banner_wrapper)'''

    # Ensures outgoing dm is acknowledged before outputting to UI (only called after receiving OK_response from server)
    def mark_dm_acknowledged():
        if pending_dm["to"] and pending_dm["message"]:

            timestamp = time.strftime("%H:%M")
            target = pending_dm["to"]

            # Create tab if it doesn't exist
            if target not in dm_histories:
                dm_histories[target] = ft.ListView(expand=True, spacing=5, auto_scroll=True)
                dm_tabs.tabs.append(ft.Tab(text=target, content=dm_histories[target]))

            # After sending the message move to the target user's tab
            for i, tab in enumerate(dm_tabs.tabs):
                if tab.text == target:
                    dm_tabs.selected_index = i
                    break

            dm_histories[target].controls.append(sent_dm_bubble(pending_dm["message"], timestamp))
            pending_dm["acknowledged"] = True # dm has received OK from server
            page.update()

    # Username panel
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

    # Active users panel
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
    def send_message(e=None):
        msg = input_box.value
        if msg:
            protocol.send(protocol.builder.CHANNEL_MESSAGE_request(current_channel, msg))

        timestamp = time.strftime("%H:%M")
        output_list_channels_messages.controls.append(
            render_channel_message("You", msg, timestamp, is_self=True)
        )
        '''# Immediately show message in UI
        timestamp = time.strftime("%H:%M")
        output_list_channels_messages.controls.append(
            ft.Container(
                content=ft.Text(f"You: {msg} ({timestamp})", color=ft.Colors.TEAL_900),
                padding=5
            )
        )'''
        input_box.value = ""
        page.update()

    def update_channel_name(e):
        channel_name.value = e.control.value

    channel_dropdown = ft.Dropdown(label="Available Channels", options=[], width=250, on_change=update_channel_name)

    # Build controls UI as a container for toggling
    channel_controls_container.content = ft.Column([
        ft.Text("Create / Join / Manage Channels", size=16, weight="bold"),
        ft.Row([
            channel_dropdown,
            ft.ElevatedButton("Join", icon=ft.Icons.LOGIN, on_click=lambda e: join_selected_channel(), height=40),
            ft.ElevatedButton("Info", icon=ft.Icons.INFO_OUTLINE, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_INFO_request(channel_name.value)), height=40),
        ], spacing=10),
        ft.Row([
            channel_name,
            channel_desc,
            ft.ElevatedButton("Create", icon=ft.Icons.ADD, on_click=lambda e: handle_create_and_join(), height=40),
        ], spacing=10),
        ft.Divider(),
        ft.Text("📡 Channel Output", size=14, weight="bold"),
        ft.Container(
            content=output_list_channels_controls,
            bgcolor=PRIMARY_BG,
            padding=10,
            border_radius=10,
            height=250,
            expand=True
        ),
    ])
    
    # Build the simplified chat view for joined channel
    channel_chat_view.content = ft.Column([
        ft.Row([
            ft.Container(
                ft.Text("📡 In Channel:", weight="bold"),
                ft.Text(current_channel, color=ft.Colors.TEAL, size=10),
                expand=True),
            ft.ElevatedButton("Leave", icon=ft.Icons.LOGOUT, on_click=lambda e: leave_channel_view(), height=40),
        ], spacing=10),
        ft.Container(
            content=output_list_channels_messages,
            bgcolor=PRIMARY_BG,
            padding=10,
            border_radius=10,
            height=300,
            expand=True
        ),
        ft.Container(
            padding=10,
            content=ft.Row([
                ft.Container(input_box, expand=True),
                ft.IconButton(icon=ft.Icons.SEND, on_click=send_message, icon_color=ft.Colors.TEAL)
            ])
        )
    ])

    # Panel which toggles between channel controls and channel chat view
    channels_panel = ft.Container(
        content=ft.Column([
            ft.Text("💬 Channels", size=20, weight="bold"),
            ft.Text("View or interact with channels below.", italic=True, size=12, color=ft.Colors.GREY_600),
            channel_controls_container,
            channel_chat_view
        ], expand=True),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )

    # Channels panel
    '''channels_panel = ft.Container(
        content=ft.Column([
            ft.Text("💬 Channels", size=20, weight="bold"),
            ft.Text("View or interact with channels below.", italic=True, size=12, color=ft.Colors.GREY_600),

            ft.ExpansionTile(
                title=ft.Text("Create / Join / Manage Channels", weight="bold"),
                initially_expanded=False,
                controls=[
                    ft.Row([
                        channel_dropdown,
                        ft.ElevatedButton("Join", icon=ft.Icons.LOGIN, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_JOIN_request(channel_name.value)), height=40)
                    ], spacing=10),
                    ft.Divider(),
                    ft.Row([
                        channel_name,
                        channel_desc,
                        ft.ElevatedButton("Create", icon=ft.Icons.ADD, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_CREATE_request(channel_name.value, channel_desc.value)), height=40),
                    ], spacing=10),
                    ft.Divider(),
                    ft.Row([
                        ft.ElevatedButton("List Channels", icon=ft.Icons.LIST, on_click=lambda e: reset_channel_list(), height=40),
                        ft.ElevatedButton("Info", icon=ft.Icons.INFO_OUTLINE, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_INFO_request(channel_name.value)), height=40),
                        ft.ElevatedButton("Leave", icon=ft.Icons.LOGOUT, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_LEFT_request(channel_name.value)), height=40),
                    ], spacing=10),
                ],
                controls_padding=10
            ),


            ft.Divider(),

            ft.Text("📡 Channel Activity", size=16, weight="bold"),

            ft.Container(
                content=output_list_channels,
                bgcolor=PRIMARY_BG,
                padding=10,
                border_radius=10,
                height=300,
                expand=True
            ),

            # Anchored message field
            ft.Container(
                padding=10,
                content=ft.Row([
                    ft.Container(input_box, expand=True),
                    ft.IconButton(icon=ft.Icons.SEND, on_click=send_message, icon_color=ft.Colors.TEAL)
                ]),
            ),
        ], expand=True),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )'''


    '''channels_panel = ft.Container(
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
                ft.ElevatedButton("List Channels", icon=ft.Icons.LIST, on_click=lambda e: reset_channel_list()),
                ft.ElevatedButton("Channel Info", icon=ft.Icons.INFO_OUTLINE, on_click=lambda e: protocol.send(protocol.builder.CHANNEL_INFO_request(channel_name.value))),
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
    )'''

    # DM panel
    dm_panel = ft.Container(
        content=ft.Column([
            ft.Text("✉️ Direct Messages", size=20, weight="bold"),
            ft.Text("Send and receive private messages.", size=12, italic=True, color=ft.Colors.GREY_600),
            
            ft.Row([dm_user_dropdown], spacing=5),
            ft.Text("📥 Inbox", size=16, weight="w600"),
            #ft.Divider(),

            ft.Container(
                content=dm_tabs,
                padding=ft.padding.only(left=0, right=0, top=0, bottom=0),  
                bgcolor=PRIMARY_BG,
                border_radius=10,
                expand=True
            ),

            # Bottom input row
            ft.Container(
                padding=10,
                content=ft.Row([
                    ft.Container(dm_input_field, expand=True),
                    ft.IconButton(
                        icon=ft.Icons.SEND,
                        icon_color=ft.Colors.TEAL,
                        on_click=lambda e: send_dm_to_selected()
                    )
                ])
            )
        ],
            spacing=10,  
            expand=True),
        padding=20,
        bgcolor=PRIMARY_BG,
        border_radius=10,
        shadow=PANEL_SHADOW,
        expand=True
    )

    content_area = ft.Column(controls=[my_username_panel], expand=True)

    def switch_panel(index):
        content_area.controls.clear()
        match index:
            case 0: content_area.controls.append(my_username_panel)
            case 1: content_area.controls.append(users_panel)
            case 2: content_area.controls.append(channels_panel)
            case 3: content_area.controls.append(dm_panel)
        page.update()

    # Side navigation rail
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
    status_text = ft.Text("Connecting...", size=12, italic=True, color=ft.Colors.TEAL)

    page.add(
        ft.Column([
            status_text,
            ft.Row([
                nav_rail,
                ft.VerticalDivider(width=1),
                content_area
            ], expand=True),
            ft.Row([
                ft.ElevatedButton("Disconnect", on_click=lambda e: show_modal_shutdown_warning())
            ], alignment=ft.MainAxisAlignment.END),
        ], expand=True)
    )

    # To reset list of active users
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

    # To reset list of channels
    def reset_channel_list():
        nonlocal channel_offset
        channel_offset = 0
        output_list_channels_controls.controls.clear()
        protocol.send(protocol.builder.CHANNEL_LIST_request(offset=channel_offset))
        page.update()

    # Shutdown dialog
    # Display shut modal dialog
    shutdown_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Confirm disconnect"),
        content=ft.Text("Are you sure you want to disconnect?"),
        actions=[
            ft.OutlinedButton("Cancel", on_click=lambda e: close_modal()),
            ft.TextButton("Disconnect", on_click=lambda e: shutdown_app()),
        ],
        actions_alignment=ft.MainAxisAlignment.END
    )
    page.dialog = shutdown_dialog

    def show_modal_shutdown_warning():
        print("Shutdown dialog triggered")
        page.open(shutdown_dialog)

    def close_modal():
        page.close(shutdown_dialog)

    def shutdown_app():
        nonlocal pending_shutdown
        pending_shutdown=True
        protocol.send(protocol.builder.DISCONNECT_request())

    async def show_shutdown_async(msg):
        # Display goodbye message (either from server or that session no longer valid)
        snack_bar = ft.SnackBar(
            content=ft.Text(msg),
            bgcolor=ft.Colors.BLUE_GREY_300,
            duration=3000,
            behavior=ft.SnackBarBehavior.FLOATING,
            show_close_icon=True
        )
        if msg=="Session not found": # When session disconnects
            page.open(snack_bar)
            page.update()
            await asyncio.sleep(1)
            page.window.destroy()
        else: # When user has called shutdown
            page.open(shutdown_dialog)
            page.update()
            page.close(shutdown_dialog)
            page.open(snack_bar)
            page.update()

            # Wait and then close if pending shutdown
            await asyncio.sleep(1)
            if pending_shutdown:
                page.window.destroy()

    send_button.on_click = send_message
    input_box.on_submit = send_message

    async def keep_ui_alive():
        while True:
            await asyncio.sleep(200) 
            status_text.value += " "  # just poke the UI
            page.update()
    page.run_task(keep_ui_alive)

    def on_protocol_ready(proto):
        nonlocal protocol, user_offset
        protocol = proto
        send_button.disabled = False
        page.update()

        async def wait_and_request_user_list():
            # Wait for both session AND a small delay to allow server-side readiness
            while not protocol.builder.session:
                await asyncio.sleep(0.05)
            await asyncio.sleep(2)  # Give handshake & server response setup some breathing room
            protocol.send(protocol.builder.USER_LIST_request(offset=0))

        page.run_task(wait_and_request_user_list)
        page.update()

    # Handling all 'tabs' and their outputs
    response_handler = ResponseHandler(
        ui_callbacks={
            'channel_event': append_output_channels, # Add to channel output
            'user_event': handle_user_event, # Handle different user functions
            'user_list': populate_user_dropdowns, # Populate dropdown dms
            'self_event': append_output_username, # Add to username output
            'error': lambda msg: asyncio.create_task(show_error_banner_async(f"{msg}")), # Display error banner
            'shutdown': lambda msg=None: asyncio.create_task(show_shutdown_async(msg)), # Shutdown server
            'welcome': lambda msg: show_welcome_toast(msg), # Display welcome message
            'status': lambda msg: update_status(msg), # Display status
            'ok_acknowledged': mark_dm_acknowledged, # For when dms sent receive ok from server
            'channel_list': populate_active_channels,
        }, 
    )

    def network_callback(data):
        response_handler.handle(data)

    threading.Thread(target=start_async_client, args=(network_callback, on_protocol_ready), daemon=True).start()

if __name__ == "__main__":
    ft.app(target=flet_main)