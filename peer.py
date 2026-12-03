"""Step 1 of SecureP2P: one plaintext message between two processes on this computer.

NOT SECURE. This file uses raw TCP. It does not encrypt messages and it does
not check who the other process is. SSH, keys, and authentication are later
steps. Run this only on 127.0.0.1.

Start the listener first, then the connector, in a second terminal:

    python peer.py server
    python peer.py client
"""

import argparse
import socket
import sys

# Localhost only. 127.0.0.1 is this computer, not the LAN and not the internet.
HOST = "127.0.0.1"
PORT = 5001

# Stop waiting if the other side never answers, so the program does not hang.
SOCKET_TIMEOUT_SECONDS = 30

# One chat line is enough for this exercise. A newline marks the end of it.
MAX_MESSAGE_BYTES = 4096


def print_not_secure_banner():
    """Say, on every run, that this channel can be read by anyone on the path."""
    print("*** NOT SECURE ***")
    print("Plaintext TCP only. No encryption. No authentication.")
    print(f"Address locked to {HOST}:{PORT} (this computer only).")
    print()


def send_text(connection, text):
    """Send one UTF-8 line. sendall keeps going until every byte is queued."""
    line = text + "\n"
    connection.sendall(line.encode("utf-8"))


def receive_text(connection):
    """Read one UTF-8 line. TCP may deliver it in several small pieces."""
    chunks = []
    total = 0

    while True:
        piece = connection.recv(1024)
        if not piece:
            # The other side closed the socket. Use whatever arrived, if any.
            break

        chunks.append(piece)
        total += len(piece)
        if b"\n" in piece or total >= MAX_MESSAGE_BYTES:
            break

    raw = b"".join(chunks)
    if not raw:
        raise ConnectionError("The other side closed the connection without a message.")

    line, separator, _rest = raw.partition(b"\n")
    if separator != b"\n" and total >= MAX_MESSAGE_BYTES:
        raise ValueError("The message was longer than this step allows.")

    return line.decode("utf-8")


def run_server():
    """Listen on localhost, accept one client, print their message, and reply."""
    print_not_secure_banner()
    print(f"Server listening on {HOST}:{PORT}. Waiting for one client.")
    print("Leave this window open, then run the client in another terminal.")

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client = None

    try:
        # Allow a quick restart if a previous server has just closed the port.
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.settimeout(SOCKET_TIMEOUT_SECONDS)
        listener.bind((HOST, PORT))
        listener.listen(1)

        try:
            client, client_address = listener.accept()
        except socket.timeout:
            print("No client connected within 30 seconds. Server stopped.")
            return

        client.settimeout(SOCKET_TIMEOUT_SECONDS)
        print(f"Client connected from {client_address[0]}:{client_address[1]}.")

        incoming = receive_text(client)
        print(f"Received: {incoming}")

        reply = f"Server received: {incoming}"
        send_text(client, reply)
        print(f"Sent reply: {reply}")
    except OSError as error:
        print(f"Server could not use {HOST}:{PORT}. {error}")
        print("If the port is already taken, close the other server and try again.")
        sys.exit(1)
    except (ConnectionError, TimeoutError, UnicodeError, ValueError) as error:
        print(f"Message exchange failed. {error}")
        sys.exit(1)
    finally:
        if client is not None:
            client.close()
        listener.close()
        print("Sockets closed.")


def run_client():
    """Ask for one line, send it to the server, and print the server's reply."""
    print_not_secure_banner()
    print(f"This client will connect to {HOST}:{PORT}.")

    try:
        message = input("Type a message and press Enter: ")
    except EOFError:
        print("No message was typed.")
        sys.exit(1)

    if message.strip() == "":
        print("Type a message before pressing Enter.")
        sys.exit(1)

    connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        connection.settimeout(SOCKET_TIMEOUT_SECONDS)
        print("Connecting...")
        connection.connect((HOST, PORT))
        print("Connected.")

        send_text(connection, message)
        print(f"Sent: {message}")

        reply = receive_text(connection)
        print(f"Reply: {reply}")
    except ConnectionRefusedError:
        print(f"Nothing is listening on {HOST}:{PORT}.")
        print("Start the server first: python peer.py server")
        sys.exit(1)
    except socket.timeout:
        print("Timed out waiting for the server. The reply did not arrive.")
        sys.exit(1)
    except (ConnectionError, TimeoutError, UnicodeError, OSError, ValueError) as error:
        print(f"Client could not finish the exchange. {error}")
        sys.exit(1)
    finally:
        connection.close()
        print("Socket closed.")


def main():
    """Choose server or client from the command line. Both modes live in this file."""
    parser = argparse.ArgumentParser(
        description="SecureP2P step 1: plaintext TCP on localhost. NOT SECURE."
    )
    parser.add_argument(
        "mode",
        choices=("server", "client"),
        help="server waits for one message; client sends one message",
    )
    arguments = parser.parse_args()

    if arguments.mode == "server":
        run_server()
    else:
        run_client()


if __name__ == "__main__":
    main()
