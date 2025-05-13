import socket
import threading
import time
import asyncio
from messages.MessageBuilder import MessageBuilder
from messages.ResponseHandler import ResponseHandler
from protocol.Codec import Codec

    


def print_menu():
    print("\n--- Chat Actions ---")
    print("1. Set Username")
    print("2. List Channels")
    print("3. Create Channel")
    print("4. Join Channel")
    print("5. Leave Channel")
    print("6. Channel Info")
    print("7. Send Channel Message")
    print("8. List Users")
    print("9. WHOIS")
    print("10. WHOAMI")
    print("11. Send Direct Message")
    print("0. Exit")

def main():
    '''Build MessageBuilder and Response Handler'''
    builder = MessageBuilder()
    handler = ResponseHandler()
    '''Create datagram socket and initialise server address.'''
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_address = (('csc4026z.link', 51825))
    sock.settimeout(5.0)
    '''Attempt to connect to the server'''
    '''Connect to server'''
    connect_msg = builder.CONNECT_request()
    sock.sendto(Codec.encode(connect_msg), server_address)
    '''handle the connection response form the server.'''
    try:
        data, address = sock.recvfrom(4096)
        '''The handler decodes the data and passes it 
            to the handler method.
            Passing !decoded data in the form of bytes'''
        handler.handle(data)
        if handler.session:
            builder.setSession(handler.session)
        else:
            print("Failed to obtain session ID")
            return
    except socket.timeout:
        print("No response from server. Exiting.")
        return
    '''Create thread to keep pinging the server.'''
    def ping():
        while True:
            time.sleep(30)
            if builder.session:
                ping_msg = builder.PING_request()
                sock.sendto(Codec.encode(ping_msg), server_address)
    threading.Thread(target=ping, daemon=True).start()

    '''Basic command line UI, No synchronisation implemented yet'''
    while True:
        print_menu()
        choice = input("Select an action: ").strip()

        if choice == "1":
            username = input("Enter new username (start with 'clear-'): ")
            msg = builder.SET_USERNAME_request(username)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "2":
            msg = builder.CHANNEL_LIST_request()
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "3":
            name = input("Channel name: ")
            desc = input("Channel description: ")
            msg = builder.CHANNEL_CREATE_request(name, desc)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "4":
            name = input("Channel to join: ")
            msg = builder.CHANNEL_JOIN_request(name)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "5":
            name = input("Channel to leave: ")
            msg = builder.CHANNEL_LEFT_request(name)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "6":
            name = input("Channel name: ")
            msg = builder.CHANNEL_INFO_request(name)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "7":
            channel = input("Channel name: ")
            message = input("Your message: ")
            msg = builder.CHANNEL_MESSAGE_request(channel, message)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "8":
            channel = input("Enter channel name (or leave blank for all): ")
            msg = builder.USER_LIST_request(channel if channel else None)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "9":
            user = input("Username to lookup: ")
            msg = builder.WHOIS_request(user)
            sock.sendto(Codec.encode(msg), server_address)
            
        elif choice == "10":
            msg = builder.CHANNEL_INFO_WHOAMI_request()
            sock.sendto(Codec.encode(msg), server_address)
          
        elif choice == "11":
            to = input("Send DM to user: ")
            message = input("Your message: ")
            msg = builder.USER_MESSAGE_request(to, message)
            sock.sendto(Codec.encode(msg), server_address)

        elif choice == "0":
            msg = builder.DISCONNECT_request()
            
            print("Disconnected.")
            break

        else:
            print("Invalid option. Try again.")

        
        '''Handle response from user input'''
        try:
            data, addr = sock.recvfrom(4096)
            '''Passing the handler !decoded data'''
            handler.handle(data)
            if handler.session:
                builder.setSession(handler.session)
        except socket.timeout:
            print('No response from server')

if __name__ == "__main__":
    main()

