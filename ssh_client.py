
import socket
import paramiko

from identity import load_private_key, get_fingerprint
from storage import is_fingerprint_approved
from ssh_chat import start_chat


SSH_HOST = "127.0.0.1"
SSH_PORT = 5002
SSH_USERNAME = "securep2p"


def connect_to_ssh_server():
    sock = None
    transport = None

    try:
        print(f"Connecting to {SSH_HOST}:{SSH_PORT}...")

        sock = socket.create_connection(
            (SSH_HOST, SSH_PORT),
            timeout=10
        )

        transport = paramiko.Transport(sock)

        # Start SSH negotiation
        transport.start_client(timeout=10)

        # Verify server identity before sending our key
        server_key = transport.get_remote_server_key()
        server_fingerprint = get_fingerprint(server_key)

        print(f"Server fingerprint: {server_fingerprint}")

        if not is_fingerprint_approved(server_fingerprint):
            print("CONNECTION REJECTED: Unknown server fingerprint.")
            print("Verify the fingerprint independently before approving it.")
            return

        print("Server fingerprint matches an approved peer.")

        # Authenticate using our Ed25519 private key
        private_key = load_private_key()

        transport.auth_publickey(
            SSH_USERNAME,
            private_key
        )

        if not transport.is_authenticated():
            print("SSH authentication failed.")
            return

        print("SSH authentication successful.")

        # Open a persistent SSH session
        channel = transport.open_session(timeout=10)

        # Start bidirectional encrypted messaging
        start_chat(channel, "remote-peer")

    except paramiko.SSHException as error:
        print(f"SSH error: {error}")

    except (OSError, TimeoutError) as error:
        print(f"Connection failed: {error}")

    finally:
        if transport is not None:
            transport.close()

        if sock is not None:
            sock.close()


if __name__ == "__main__":
    connect_to_ssh_server()
