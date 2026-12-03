
import socket
import threading

import paramiko

from identity import load_private_key, get_fingerprint
from storage import is_fingerprint_approved
from ssh_chat import start_chat


SSH_HOST = "127.0.0.1"
SSH_PORT = 5002
SSH_USERNAME = "securep2p"


class SecureP2PServer(paramiko.ServerInterface):

    def check_auth_publickey(self, username, key):
        if username != SSH_USERNAME:
            print(f"Rejected unexpected username: {username}")
            return paramiko.AUTH_FAILED

        fingerprint = get_fingerprint(key)

        print(f"Incoming public-key fingerprint: {fingerprint}")

        if is_fingerprint_approved(fingerprint):
            print("Public key approved.")
            return paramiko.AUTH_SUCCESSFUL

        print("Public key rejected: fingerprint not approved.")
        return paramiko.AUTH_FAILED

    def get_allowed_auths(self, username):
        return "publickey"

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED

        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED


def start_ssh_server():
    host_key = load_private_key()

    print("SecureP2P SSH messaging server starting...")
    print(f"Host fingerprint: {get_fingerprint(host_key)}")
    print(f"Listening on {SSH_HOST}:{SSH_PORT}")
    print("Waiting for an SSH connection...")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1
        )

        server_socket.bind((SSH_HOST, SSH_PORT))
        server_socket.listen(5)

        try:
            while True:
                client_socket, address = server_socket.accept()

                print(f"\nConnection from: {address}")

                transport = paramiko.Transport(client_socket)

                try:
                    transport.add_server_key(host_key)

                    server = SecureP2PServer()
                    transport.start_server(server=server)

                    channel = transport.accept(timeout=30)

                    if channel is None:
                        print("No authenticated SSH session was opened.")
                        continue

                    if not transport.is_authenticated():
                        print("SSH authentication failed.")
                        channel.close()
                        continue

                    print("SSH authentication successful.")

                    # Keep the SSH channel open for actual messaging.
                    start_chat(channel, "remote-peer")

                except paramiko.SSHException as error:
                    print(f"SSH error: {error}")

                finally:
                    transport.close()

        except KeyboardInterrupt:
            print("\nSSH server stopped.")


if __name__ == "__main__":
    start_ssh_server()
